#!/usr/bin/env python3
"""广电总局名录快照生成：data/cnnrta/raw/<YYYY-MM>/*.xlsx -> data/cnnrta/<YYYY-MM>.json。

原始表统一按 xlsx 归档在 data/cnnrta/raw/<YYYY-MM>/（总局下发的 .xls 是 BIFF8 二进制，
openpyxl 读不了，收到后一次性转成 xlsx 再归档，只换容器格式、单元格内容不变）。
解析结果就是 data/cnnrta/<YYYY-MM>.json，不再保留其它中间格式。
每份表的转换前后指纹、原始文件名与发布页记在同目录 manifest.tsv。

用法：
    python scripts/gen_cnnrta.py --month 2026-09            # 生成/覆盖快照
    python scripts/gen_cnnrta.py --month 2026-09 --check    # 只比对，不写盘
    python scripts/gen_cnnrta.py --month 2026-09 --report   # 只打印统计

快照字段（docs/data-model.md「广电总局名录快照」一节）：
    prefecture[]  prov / level / name / license / tv[] / tvOverseas[] / radio[] / tvCount / radioCount
    education[]   prov / level / name / license / sponsor / tv[] / tvCount
    paid[]        type / owner / name
    mobile[]      owner / name / callSign
    county[]      prov / name / license
    fm[] / mw[]   seq / prov / city / county / station / freq / power / program
    networkLicense[]  seq / unit

非季度表沿用：FM / MW《经批准可使用频率频道表》与《信息网络传播视听节目许可证》目录
不随季度发布，某季未归档时自动沿用更早月份的原件（取最近一个有归档的月份），
并在快照里记 carriedFrom{key: 月份}。季度表（prefecture / county / education / paid / mobile）
仍必须齐备，缺一份即退出。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "cnnrta" / "raw"
SNAP_DIR = ROOT / "data" / "cnnrta"
COUNT_EXCEPTIONS = SNAP_DIR / "count-exceptions.tsv"

FILES = {
    "prefecture": "prefecture.xlsx",
    "education": "education.xlsx",
    "paid": "paid.xlsx",
    "mobile": "mobile.xlsx",
    "county": "county.xlsx",
    "fm": "freq-fm.xlsx",
    "mw": "freq-mw.xlsx",
    "networkLicense": "network-license.xlsx",
}

# 非季度表：本季未归档时允许沿用更早月份的原件（月份取最近一个有该表的归档目录）
CARRY_KEYS = ("fm", "mw", "networkLicense")

# 「广播节目：」标记；全角空格与半角空格都出现过
RADIO_MARK = re.compile(r"广播节目\s*[:：]?")
# 「仅限境外落地的频道：」标记
OVERSEAS_MARK = re.compile(r"仅限境外落地(?:的)?频道\s*[:：]?")
ITEM_SPLIT = re.compile(r"\s*\d+\s*[.．、]\s*")
ANNOT = re.compile(r"[（(][^（）()]*[）)]")


def load(path: Path) -> list[list]:
    import openpyxl

    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:
        rows = []
        for ws in wb.worksheets:
            for row in ws.iter_rows(values_only=True):
                cells = ["" if c is None else c for c in row]
                while cells and cells[-1] == "":
                    cells.pop()
                rows.append(cells)
            rows.append([])  # 表间分隔
        return rows
    finally:
        wb.close()


def clean(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value).replace("\u3000", " ")
    return re.sub(r"\s+", " ", text).strip()


def license_str(value) -> str:
    text = clean(value)
    return text[:-2] if text.endswith(".0") else text


def items(text) -> list[str]:
    """把「1.综合频道（高标清同播）2.文艺频道」拆成条目，去掉纯标记片段。

    以「；」先切段：条目编号（N.）是条目的唯一标记，因此
      · 带编号的段 → 按编号逐条拆；
      · 不带编号的段 → 只有在该台还没有任何条目时才当作「无编号的单条频道名」，
        否则视为附注（如央广「开办44种语言国际传播节目」）丢弃。
    """
    body = str(text).replace("\u3000", " ")
    out: list[str] = []
    for seg in re.split(r"[；;]", body):
        chunks = ITEM_SPLIT.split(clean(seg))
        payload = chunks[1:] if len(chunks) > 1 else (chunks if not out else [])
        for part in payload:
            part = OVERSEAS_MARK.sub("", clean(part)).strip()
            part = re.sub(r"^(电视节目|电视频道|广播节目)\s*[:：]?\s*", "", part).strip()
            part = part.strip(" ;；、。")
            if part and part not in ("电视节目", "电视频道", "广播节目"):
                out.append(part)
    return out


def split_overseas(text: str) -> tuple[str, str]:
    m = OVERSEAS_MARK.search(text)
    if not m:
        return text, ""
    return text[: m.start()], text[m.end():]


def to_int(value):
    text = clean(value)
    if not text:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def gen_prefecture(rows: list[list]) -> list[dict]:
    out = []
    for row in rows:
        if len(row) < 4:
            continue
        if clean(row[0]) in ("省份", ""):
            continue
        prov, level, name = clean(row[0]), clean(row[1]), clean(row[2])
        if not name:
            continue
        lic = license_str(row[3])
        text = row[4] if len(row) > 4 else ""
        # 列数决定形态：6 列 = 只有广播的持证台；7 列且「广播频率」为空 = 只有电视的持证台
        if len(row) == 6:
            kind, radio_count, tv_count = "radio", to_int(row[5]), 0
        elif len(row) == 7:
            radio_count, tv_count = to_int(row[5]), to_int(row[6])
            kind = "tv" if clean(row[5]) == "" else "both"
        else:
            kind, radio_count, tv_count = "both", None, None
        if kind == "radio":
            tv_part, radio_part = "", str(text)
        elif kind == "tv":
            tv_part, radio_part = str(text), ""
        else:
            m = RADIO_MARK.search(str(text))
            if m:
                tv_part, radio_part = str(text)[: m.start()], str(text)[m.end():]
            else:
                tv_part, radio_part = str(text), ""
        tv_dom, tv_ov = split_overseas(tv_part)
        out.append({
            "prov": prov,
            "level": level,
            "name": name,
            "license": lic,
            "tv": items(tv_dom),
            "tvOverseas": items(tv_ov),
            "radio": items(radio_part),
            "tvCount": tv_count,
            "radioCount": radio_count,
        })
    return out


def load_count_exceptions() -> dict[tuple[str, str, str], dict]:
    """读取「原表统计列 vs 节目列」已知差异。"""
    if not COUNT_EXCEPTIONS.exists():
        return {}
    out = {}
    for line in COUNT_EXCEPTIONS.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#") or line.startswith("month\t"):
            continue
        cols = line.split("\t")
        if len(cols) < 7:
            continue
        month, prov, name = cols[0].strip(), cols[1].strip(), cols[2].strip()
        out[(month, prov, name)] = {
            "tvCount": to_int(cols[3]),
            "radioCount": to_int(cols[4]),
            "tvActual": to_int(cols[5]),
            "radioActual": to_int(cols[6]),
            "note": cols[7].strip() if len(cols) > 7 else "",
        }
    return out


def count_mismatches(doc: dict) -> list[dict]:
    """原表统计列与节目列条数不一致的持证台。"""
    out = []
    for x in doc.get("prefecture", []):
        tv = len(x.get("tv") or [])
        ov = len(x.get("tvOverseas") or [])
        radio = len(x.get("radio") or [])
        tv_count = x.get("tvCount") or 0
        radio_count = x.get("radioCount") or 0
        if tv_count != tv + ov or radio_count != radio:
            out.append({
                "prov": x.get("prov") or "",
                "name": x.get("name") or "",
                "tvCount": tv_count,
                "tvActual": tv + ov,
                "radioCount": radio_count,
                "radioActual": radio,
            })
    return out


def count_errors(month: str, doc: dict) -> tuple[list[dict], list[str]]:
    """返回 (未登记的差异, 错误信息)；已登记且数字一致的差异不报错。"""
    exceptions = load_count_exceptions()
    mismatches = count_mismatches(doc)
    unexpected = []
    errors = []
    for m in mismatches:
        key = (month, m["prov"], m["name"])
        ex = exceptions.get(key)
        if not ex:
            unexpected.append(m)
            continue
        if (ex["tvCount"], ex["radioCount"], ex["tvActual"], ex["radioActual"]) != (
                m["tvCount"], m["radioCount"], m["tvActual"], m["radioActual"]):
            errors.append("%s %s 的统计差异与 exceptions 不一致（例外记录已过期）" % (m["prov"], m["name"]))
    return unexpected, errors


def gen_education(rows: list[list]) -> list[dict]:
    out = []
    for row in rows:
        if len(row) < 5:
            continue
        if clean(row[0]) in ("省份", ""):
            continue
        name = clean(row[2])
        if not name:
            continue
        tv = items(row[5]) if len(row) > 5 else []
        out.append({
            "prov": clean(row[0]),
            "level": clean(row[1]),
            "name": name,
            "license": license_str(row[3]),
            "sponsor": clean(row[4]),
            "tv": tv,
            "tvCount": len(tv),
        })
    return out


def gen_paid(rows: list[list]) -> list[dict]:
    out = []
    kind = ""
    for row in rows:
        if len(row) < 4:
            continue
        if clean(row[0]) == "类型" or clean(row[1]) == "序号":
            continue
        cur = re.sub(r"\s+", "", clean(row[0])) or kind
        if not cur or not re.fullmatch(r"\d+(\.0)?", clean(row[1])):
            continue
        kind = cur
        out.append({"type": cur, "owner": clean(row[2]), "name": clean(row[3])})
    return out


def gen_mobile(rows: list[list]) -> list[dict]:
    out = []
    for row in rows:
        if len(row) < 4:
            continue
        if clean(row[0]) == "序号":
            continue
        out.append({"owner": clean(row[1]), "name": clean(row[2]), "callSign": clean(row[3])})
    return out


def gen_county(rows: list[list]) -> list[dict]:
    out = []
    for row in rows:
        if len(row) < 3:
            continue
        prov, name = clean(row[0]), clean(row[1])
        if prov == "省份" or not name:
            continue
        out.append({"prov": prov, "name": name, "license": license_str(row[2])})
    return out


def gen_freq(rows: list[list], band: str) -> list[dict]:
    """FM 表首行是表题，MW 表是两行表头（第二行才有 省/区/县）。"""
    out = []
    for row in rows:
        if len(row) < 7:
            continue
        seq = to_int(row[0])
        if seq is None:
            continue
        if band == "FM":
            prov, city, county, station = clean(row[1]), clean(row[2]), clean(row[3]), clean(row[4])
            freq, power, program = row[5], row[6], row[7] if len(row) > 7 else ""
        else:
            prov, city, county, station = clean(row[1]), clean(row[2]), clean(row[3]), ""
            freq, power, program = row[4], row[5], row[6]
        out.append({
            "seq": seq,
            "prov": prov,
            "city": city,
            "county": county,
            "station": station,
            "freq": clean(freq),
            "power": clean(power),
            "program": clean(program),
        })
    return out


def gen_network_license(rows: list[list]) -> list[dict]:
    out = []
    for row in rows:
        if len(row) < 2:
            continue
        seq = to_int(row[0])
        unit = clean(row[1])
        if seq is None or not unit or unit == "单位名称":
            continue
        out.append({"seq": seq, "unit": unit})
    return out


def latest_month() -> str:
    """data/cnnrta/ 下最新的快照月份；CI 与日常重算用它当默认值。"""
    months = sorted(p.stem for p in SNAP_DIR.glob("*.json"))
    if not months:
        sys.exit("data/cnnrta/ 下没有快照，请用 --month 指定月份")
    return months[-1]


def resolve_sources(month: str) -> tuple[dict[str, Path], dict[str, str]]:
    """解析本季源表路径；非季度表缺档时回溯更早月份，返回 (路径, 沿用月份)。"""
    src = RAW / month
    resolved: dict[str, Path] = {}
    carried: dict[str, str] = {}
    for key, name in FILES.items():
        path = src / name
        if path.exists():
            resolved[key] = path
            continue
        if key not in CARRY_KEYS:
            sys.exit(f"缺少 {src} 下的源表：{name}")
        for prior in sorted((p for p in RAW.iterdir() if p.is_dir() and p.name < month), reverse=True):
            if (prior / name).exists():
                resolved[key] = prior / name
                carried[key] = prior.name
                break
        else:
            sys.exit(f"缺少 {name}：本季未归档，更早月份也没有归档")
    return resolved, carried


def build(month: str) -> dict:
    src, carried = resolve_sources(month)
    data = {key: load(path) for key, path in src.items()}
    doc = {
        "month": month,
        "prefecture": gen_prefecture(data["prefecture"]),
        "education": gen_education(data["education"]),
        "paid": gen_paid(data["paid"]),
        "mobile": gen_mobile(data["mobile"]),
        "county": gen_county(data["county"]),
        "fm": gen_freq(data["fm"], "FM"),
        "mw": gen_freq(data["mw"], "MW"),
        "networkLicense": gen_network_license(data["networkLicense"]),
    }
    if carried:
        doc["carriedFrom"] = carried
    return doc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default=None, help="快照月份 YYYY-MM（对应 raw/<月>/）；缺省取最新快照月份")
    ap.add_argument("--check", action="store_true", help="只比对现有快照，不写盘")
    ap.add_argument("--report", action="store_true", help="只打印统计")
    args = ap.parse_args()

    if args.month is None:
        args.month = latest_month()


    doc = build(args.month)
    stats = {k: len(v) for k, v in doc.items() if isinstance(v, list)}
    print("snapshot %s: %s" % (args.month, stats))
    tv = sum(len(x["tv"]) for x in doc["prefecture"])
    ov = sum(len(x["tvOverseas"]) for x in doc["prefecture"])
    radio = sum(len(x["radio"]) for x in doc["prefecture"])
    print("prefecture 节目条数：电视 %d（另境外 %d）/ 广播 %d" % (tv, ov, radio))
    print("原表统计列合计：电视 %d / 广播 %d" % (
        sum(x["tvCount"] or 0 for x in doc["prefecture"]),
        sum(x["radioCount"] or 0 for x in doc["prefecture"])))
    mismatches = count_mismatches(doc)
    exceptions = load_count_exceptions()
    for m in mismatches:
        known = (args.month, m["prov"], m["name"]) in exceptions
        print("WARN 统计列不一致（%s）：%s %s 电视 %d/%d 广播 %d/%d" % (
            "已登记" if known else "未登记", m["prov"], m["name"],
            m["tvActual"], m["tvCount"], m["radioActual"], m["radioCount"]))
    unexpected, errors = count_errors(args.month, doc)
    for e in errors:
        print("ERROR", e)
    for m in unexpected:
        print("ERROR 未登记的统计列差异：%s %s（电视 %d/%d，广播 %d/%d）" % (
            m["prov"], m["name"], m["tvActual"], m["tvCount"], m["radioActual"], m["radioCount"]))
    if args.check:
        target = SNAP_DIR / ("%s.json" % args.month)
        if not target.exists():
            print("DIFF 缺少快照 %s" % target)
            return 1
        if json.loads(target.read_text(encoding="utf-8")) != doc:
            print("DIFF 快照与源表不一致：%s" % target)
            return 1
        if unexpected or errors:
            return 1
        print("OK 快照与源表一致；统计差异已登记 %d 条" % len(mismatches))
        return 0
    if args.report:
        return 0
    if unexpected or errors:
        print("未写快照：先登记或复核统计差异")
        return 1
    target = SNAP_DIR / ("%s.json" % args.month)
    target.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote %s" % target.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
