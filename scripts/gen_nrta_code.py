#!/usr/bin/env python3
"""GY/T 418-2024 附录 A 频道编号 -> channels[].refs.nrtaCode。

口径（保守，宁可留空也不猜）：
- 只处理电视频道（mediaType=tv）、非付费（category != paid）、许可证为 7 位、且该许可证在本月快照中的频道；
- 2026-12 补充批次（带 `refs.evidenceTier`）**不赋码**：它们只有机构级依据、没有总局「节目设置」条目；
- 编号 = 许可证 + 3 位「节目设置」排列序号（从 1 起）；
- 付费频道不在本脚本范围：附录 A.2 是 PT 开头的 8 位，且《付费频道名录》没有编号列，公开数据推不出；
- 匹配顺序：人工覆盖 -> 名称/别名归一化相等 -> 卫视规则 -> 单条目机构 -> 含「国际」 -> 归一化后缀；
  每个候选都要求在该机构的条目里**唯一**命中，否则留空；
- 归一化只去「画质」标注（高标清/4K/8K/同播），蒙语/汉语/藏语/维语/内地版等限定词保留，
  否则兄弟频道会互相串号；
- 带境外版本标记（欧洲/美洲/境外/长城/香港版/澳门版）的名称一律留空；
- 同一编号被两条频道命中时两条都不写，进报告等人工裁决。

用法：
    python scripts/gen_nrta_code.py --report    # 只打印统计与未匹配清单
    python scripts/gen_nrta_code.py --check     # 比对 channels.json 是否与规则产出一致
    python scripts/gen_nrta_code.py             # 写回 channels.json

人工覆盖表 data/channels/nrta-overrides.tsv（三列：channel_id / nrta_code / note；nrta_code 写 none 表示明确无码）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAP_DIR = ROOT / "data" / "cnnrta"
CHANNELS = ROOT / "data" / "channels" / "channels.json"
OVERRIDES = ROOT / "data" / "channels" / "nrta-overrides.tsv"

OVERSEAS_MARKERS = ("欧洲", "美洲", "境外", "长城", "香港版", "澳门版")
QUALITY = re.compile(r"[（(][^（）()]*?(?:高标清|超高清|高清|4K|8K|同播|播出)[^（）()]*?[）)]")
BRACKETS = re.compile(r"[（）()]")
DROP = re.compile(r"[·・\-—_ \t\u3000、，,。．.：:；;/]")
STRIP_WORDS = ("频道", "频率")


def norm(value) -> str:
    text = QUALITY.sub("", str(value or ""))
    text = BRACKETS.sub("", text)
    text = DROP.sub("", text)
    for word in STRIP_WORDS:
        text = text.replace(word, "")
    return text.lower()


def latest_month() -> str:
    months = sorted(p.stem for p in SNAP_DIR.glob("*.json"))
    if not months:
        sys.exit("data/cnnrta/ 下没有快照")
    return months[-1]


def load_snapshot(month: str) -> dict:
    path = SNAP_DIR / ("%s.json" % month)
    if not path.exists():
        sys.exit("缺少快照 %s" % path)
    return json.loads(path.read_text(encoding="utf-8"))


def build_codes(snapshot: dict) -> dict:
    """许可证 -> [(nrta_code, 机构名, 节目设置条目)]，序号即条目在该机构 tv[] 中的位置。"""
    by_license = {}
    for section in ("prefecture", "education"):
        for org in snapshot.get(section) or []:
            license_no = str(org.get("license") or "")
            if not re.fullmatch(r"[0-9]{7}", license_no):
                continue
            for index, item in enumerate(org.get("tv") or []):
                code = license_no + ("%03d" % (index + 1))
                by_license.setdefault(license_no, []).append((code, org["name"], item))
    return by_license


def load_overrides() -> dict:
    if not OVERRIDES.exists():
        return {}
    out = {}
    with OVERRIDES.open(encoding="utf-8", newline="") as handle:
        for line in handle:
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.rstrip("\n").split("\t")
            if parts[0] == "channel_id":
                continue
            if len(parts) >= 2 and parts[1].strip():
                out[parts[0].strip()] = parts[1].strip()
    return out


def suffix_hit(item_text: str, token: str) -> bool:
    """条目归一化后与频道名互为后缀（如「石家庄新闻综合」vs「新闻综合」）。"""
    text = norm(item_text)
    if not text:
        return False
    if text.endswith(token):
        return True
    return len(text) >= 2 and token.endswith(text)


def pick(cand, channel):
    names = [channel.get("name")] + list(channel.get("aliases") or [])
    normed = [n for n in (norm(x) for x in names) if n]

    hits = [item for item in cand if norm(item[2]) in normed]
    if len(hits) == 1:
        return hits[0], "exact"

    if "卫视" in str(channel.get("name") or ""):
        hits = [item for item in cand if "卫视" in norm(item[2])] or [
            item for item in cand if "综合" in norm(item[2])
        ]
        if len(hits) == 1:
            return hits[0], "satellite"

    if len(cand) == 1:
        return cand[0], "single"

    if "国际" in str(channel.get("name") or ""):
        hits = [item for item in cand if "国际" in norm(item[2])]
        if len(hits) == 1:
            return hits[0], "international"

    for token in normed:
        if len(token) < 2:
            continue
        hits = [item for item in cand if suffix_hit(item[2], token)]
        if len(hits) == 1:
            return hits[0], "suffix"
    return None, "unmatched"


def plan(snapshot: dict) -> dict:
    by_license = build_codes(snapshot)
    overrides = load_overrides()
    payload = json.loads(CHANNELS.read_text(encoding="utf-8"))
    resolved = {}
    reasons = {}

    for channel in payload["channels"]:
        cid = channel["id"]
        name = channel.get("name") or ""
        if cid in overrides:
            value = overrides[cid]
            if value.lower() == "none":
                reasons.setdefault("override-none", []).append((cid, name))
                continue
            resolved[cid] = (value, "override", "")
            continue
        if (channel.get("refs") or {}).get("evidenceTier"):
            # 2026-12 补充批次：只有机构级依据，没有总局「节目设置」条目，不赋国标码。
            reasons.setdefault("supplement", []).append((cid, name))
            continue
        if channel.get("mediaType") != "tv":
            reasons.setdefault("not-tv", []).append((cid, name))
            continue
        license_no = str((channel.get("refs") or {}).get("nrtaLicense") or channel.get("license") or "")
        license_no = license_no[:-2] if license_no.endswith(".0") else license_no
        if channel.get("category") == "paid" or license_no == "paid":
            reasons.setdefault("paid", []).append((cid, name))
            continue
        if not re.fullmatch(r"[0-9]{7}", license_no):
            reasons.setdefault("no-license", []).append((cid, name))
            continue
        cand = by_license.get(license_no)
        if not cand:
            reasons.setdefault("license-not-in-snapshot", []).append((cid, name))
            continue
        if any(marker in name for marker in OVERSEAS_MARKERS):
            reasons.setdefault("overseas-version", []).append((cid, name))
            continue
        hit, how = pick(cand, channel)
        if hit is None:
            reasons.setdefault("unmatched", []).append((cid, name, license_no))
            continue
        resolved[cid] = (hit[0], how, hit[2])

    used = {}
    for cid, value in resolved.items():
        used.setdefault(value[0], []).append(cid)
    conflicts = {code: ids for code, ids in used.items() if len(ids) > 1}
    for code, ids in conflicts.items():
        for cid in ids:
            resolved.pop(cid, None)
            reasons.setdefault("code-conflict", []).append((cid, code))

    return {
        "month": snapshot.get("month"),
        "payload": payload,
        "resolved": resolved,
        "reasons": reasons,
        "conflicts": conflicts,
    }


def apply_plan(result: dict) -> dict:
    month = result["month"]
    resolved = result["resolved"]
    for channel in result["payload"]["channels"]:
        refs = channel.setdefault("refs", {})
        entry = resolved.get(channel["id"])
        if entry:
            code = entry[0]
            refs["nrtaCode"] = code
            refs["nrtaCodeMonth"] = month
            refs["nrtaCodeBasis"] = code[:7] + ":" + code[7:]
            refs["nrtaCodeKind"] = "public"
        else:
            for key in ("nrtaCode", "nrtaCodeMonth", "nrtaCodeBasis", "nrtaCodeKind"):
                refs.pop(key, None)
    return result["payload"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--month", help="快照月份，默认最新")
    parser.add_argument("--report", action="store_true", help="只打印统计")
    parser.add_argument("--check", action="store_true", help="只比对，不写盘")
    args = parser.parse_args()

    month = args.month or latest_month()
    result = plan(load_snapshot(month))
    counts = {key: len(value) for key, value in result["reasons"].items()}
    print("快照 %s：可赋码 %d 条；未赋码 %d 条 %s" % (
        month, len(result["resolved"]), sum(counts.values()), counts))
    if result["conflicts"]:
        print("编号冲突 %d 组：%s" % (len(result["conflicts"]), list(result["conflicts"])[:5]))

    if args.report:
        for how in ("satellite", "single", "international", "suffix"):
            rows = [cid for cid, value in result["resolved"].items() if value[1] == how]
            print("  %-14s %d" % (how, len(rows)))
        for key in ("unmatched", "code-conflict", "override-none", "overseas-version",
                    "no-license", "license-not-in-snapshot", "paid", "not-tv"):
            if key in result["reasons"]:
                print("  %-22s %d" % (key, len(result["reasons"][key])))
        for row in result["reasons"].get("unmatched", [])[:15]:
            print("    unmatched:", " | ".join(str(x) for x in row))
        return 0

    if args.check:
        current = json.loads(CHANNELS.read_text(encoding="utf-8"))
        expected = apply_plan(json.loads(json.dumps(result)))
        if current != expected:
            print("DIFF channels.json 与规则产出不一致")
            return 1
        print("OK channels.json 与规则产出一致")
        return 0

    payload = apply_plan(result)
    CHANNELS.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote channels.json：赋码 %d 条" % len(result["resolved"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
