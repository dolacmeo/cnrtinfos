#!/usr/bin/env python3
"""广播频率生成：data/channels/frequencies.tsv -> data/channels/channels.json。

用法：
    python scripts/gen_frequencies.py --report   # 只统计，不写文件
    python scripts/gen_frequencies.py --write    # 写入 channels.json
    python scripts/gen_frequencies.py --check    # 校验 channels.json 是否与 TSV 一致

TSV 列：number / band / value / unit / city / source / note / updatedAt
    band      FM / AM / MW / SW / DAB
    unit      FM、DAB 用 MHz；AM、MW、SW 用 kHz
    city      覆盖地区（地级市名，多个用「、」分隔；全国覆盖写「全国」）
    source    该条频率的来源 URL（写入 refs.frequencySources 去重汇总）
    updatedAt 该来源自身的日期（公告日期 / 页面日期 / 源表日期），写入 refs.frequencyUpdatedAt（取该频道各条中最晚的一个）
              留空 = 来源日期未记录（早期收录），不臆测
    sourceTier 来源层级，1 = 总局（最终依据）/ 2 = 持证台官网·省局公示 / 3 = 百科·聚合站·台标图面（仅参考）
              写入 refs.frequencySourceTier（取该频道各条中最优的一个，数字小者优先）

只处理 mediaType=radio 的频道；TSV 中出现电视或不存在的台号会报错。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANNELS = ROOT / "data" / "channels" / "channels.json"
FREQUENCIES = ROOT / "data" / "channels" / "frequencies.tsv"
BAND_UNITS = {"FM": "MHz", "DAB": "MHz", "AM": "kHz", "MW": "kHz", "SW": "kHz"}


def load_table() -> dict[str, list[dict]]:
    table: dict[str, list[dict]] = defaultdict(list)
    if not FREQUENCIES.exists():
        return table
    for lineno, raw in enumerate(FREQUENCIES.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cols = line.split("\t")
        if len(cols) < 6:
            raise SystemExit(f"{FREQUENCIES}:{lineno}: 至少需要 number/band/value/unit/city/source 六列")
        number, band, value, unit, city, source = [c.strip() for c in cols[:6]]
        note = cols[6].strip() if len(cols) > 6 else ""
        updated_at = cols[7].strip() if len(cols) > 7 else ""
        if updated_at and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", updated_at):
            raise SystemExit(f"{FREQUENCIES}:{lineno}: updatedAt 应为 YYYY-MM-DD 或留空：{updated_at!r}")
        tier = cols[8].strip() if len(cols) > 8 else ""
        if tier and tier not in ("1", "2", "3"):
            raise SystemExit(f"{FREQUENCIES}:{lineno}: sourceTier 只能是 1/2/3 或留空：{tier!r}")
        if not re.fullmatch(r"\d{10}", number):
            raise SystemExit(f"{FREQUENCIES}:{lineno}: number 必须是 10 位台号：{number!r}")
        if band not in BAND_UNITS:
            raise SystemExit(f"{FREQUENCIES}:{lineno}: band 非法：{band!r}")
        try:
            num = float(value)
        except ValueError:
            raise SystemExit(f"{FREQUENCIES}:{lineno}: value 不是数字：{value!r}") from None
        if num <= 0:
            raise SystemExit(f"{FREQUENCIES}:{lineno}: value 必须为正数：{value!r}")
        # 频段合理性：FM 60–108 MHz、AM/MW 500–1710 kHz、SW 2000–30000 kHz；越界一律拒收
        rng = {"FM": (60.0, 108.0), "AM": (500.0, 1710.0), "MW": (500.0, 1710.0), "SW": (2000.0, 30000.0)}.get(band)
        if rng and not (rng[0] <= num <= rng[1]):
            raise SystemExit(f"{FREQUENCIES}:{lineno}: {band} {num:g} 超出频段范围 {rng[0]:g}–{rng[1]:g}")
        if unit != BAND_UNITS[band]:
            raise SystemExit(f"{FREQUENCIES}:{lineno}: unit 与 band 不匹配：{band} {unit!r}")
        if not city:
            raise SystemExit(f"{FREQUENCIES}:{lineno}: city 不能为空")
        if not source.startswith(("http://", "https://")):
            raise SystemExit(f"{FREQUENCIES}:{lineno}: source 必须是 URL：{source!r}")
        table[number].append({"band": band, "value": num, "unit": unit, "city": city, "source": source,
                             "note": note, "updatedAt": updated_at,
                             "tier": int(tier) if tier else None})
    return table


def build(channels: list[dict], table: dict[str, list[dict]]):
    by_number = {ch["number"]: ch for ch in channels}
    for number in table:
        if number not in by_number:
            raise SystemExit(f"frequencies.tsv 中的台号不在 channels.json：{number}")
        if by_number[number].get("mediaType") != "radio":
            raise SystemExit(f"frequencies.tsv 中的台号不是广播频道：{number}")
    stats: Counter = Counter()
    changed = 0
    for ch in channels:
        items = table.get(ch["number"], [])
        freqs = [{"band": it["band"], "value": it["value"], "unit": it["unit"], "city": it["city"]} for it in items]
        refs = ch.setdefault("refs", {})
        sources = sorted({it["source"] for it in items})
        dates = sorted({it["updatedAt"] for it in items if it["updatedAt"]})
        updated = dates[-1] if dates else None
        tiers = sorted({it["tier"] for it in items if it["tier"]})
        tier = tiers[0] if tiers else None
        before = (ch.get("frequencies", []), refs.get("frequencySources"), refs.get("frequencyUpdatedAt"),
                  refs.get("frequencySourceTier"))
        after = (freqs, sources or None, updated, tier)
        if after != before:
            changed += 1
        ch["frequencies"] = freqs
        if sources:
            refs["frequencySources"] = sources
        else:
            refs.pop("frequencySources", None)
        if updated:
            refs["frequencyUpdatedAt"] = updated
        else:
            refs.pop("frequencyUpdatedAt", None)
        if tier:
            refs["frequencySourceTier"] = tier
        else:
            refs.pop("frequencySourceTier", None)
        stats[ch.get("level") or "?"] += 1 if freqs else 0
    return stats, changed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true", help="只统计，不写文件")
    ap.add_argument("--write", action="store_true", help="写入 channels.json")
    ap.add_argument("--check", action="store_true", help="只校验，不写盘")
    args = ap.parse_args()
    payload = json.loads(CHANNELS.read_text(encoding="utf-8"))
    channels = payload["channels"]
    table = load_table()
    stats, changed = build(channels, table)
    total = sum(len(v) for v in table.values())
    print(f"frequencies: {total} 条，覆盖 {len(table)} 个频道；按层级 {dict(stats)}")
    if args.check:
        if changed:
            print(f"DIFF {changed} 个频道与 frequencies.tsv 不一致")
            return 1
        print("OK channels.json 与 frequencies.tsv 一致")
        return 0
    if args.write:
        CHANNELS.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {CHANNELS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
