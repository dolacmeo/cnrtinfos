#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""频率来源待改进清单：从 channels.json 现算，替代手工维护的 frequency-need-verify.tsv。

口径：
  - 有频率且 sourceTier=3（百科 / 聚合站 / 台标图面）的频道；
  - 有频率且 sourceTier=2 但没有 refs.frequencyUpdatedAt 的频道；
  - sourceTier 缺失但有频率的频道。
这些数据照常发布、不下架；只有出现层级 1/2 且带公告日期的来源时才替换。

用法：
    python scripts/gen_frequency_verify.py            # 打印统计
    python scripts/gen_frequency_verify.py --write    # 写入 TSV
    python scripts/gen_frequency_verify.py --check    # 只比对，CI 用
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANNELS = ROOT / "data" / "channels" / "channels.json"
OUT = ROOT / "data" / "channels" / "candidates" / "frequency-need-verify.tsv"

HEADER = [
    "# 频率来源待改进清单：缺来源日期，或只靠层级 3（百科/聚合/台标图面）来源。",
    "# 由 scripts/gen_frequency_verify.py 从 channels.json 生成，不要手改。",
    "# 口径：这些数据照常发布、不下架；只在出现层级 1/2 且带公告日期的来源时才替换。",
    "# action=补日期：频率可用，只需回访补来源日期；action=等更优来源替换：来源层级不足，等更好信源再换。",
    "number\tname\tlevel\tprovince\tfreqCount\tsourceTier\tissue\taction\tsources",
]


def load_channels() -> list[dict]:
    return json.loads(CHANNELS.read_text(encoding="utf-8"))["channels"]


def build_rows(channels: list[dict]) -> list[list[str]]:
    rows = []
    for ch in channels:
        freqs = ch.get("frequencies") or []
        if not freqs:
            continue
        refs = ch.get("refs") or {}
        tier = refs.get("frequencySourceTier")
        tier_s = "" if tier is None else str(tier)
        updated = (refs.get("frequencyUpdatedAt") or "").strip()
        if tier_s == "3":
            issue = "缺日期+仅层级3来源" if not updated else "仅有层级3来源"
            action = "补日期+等更优来源替换" if not updated else "等更优来源替换"
        elif tier_s == "2" and not updated:
            issue, action = "缺日期", "补日期"
        elif not tier_s:
            issue, action = "缺来源层级", "补来源层级"
        else:
            continue
        sources = " ".join(refs.get("frequencySources") or [])
        region = ch.get("region") or {}
        rows.append([
            ch["number"],
            ch.get("name") or "",
            ch.get("level") or "",
            region.get("province") or "",
            str(len(freqs)),
            tier_s,
            issue,
            action,
            sources,
        ])
    rows.sort(key=lambda r: r[0])
    return rows


def render(rows: list[list[str]]) -> str:
    return "\n".join(HEADER + ["\t".join(r) for r in rows]) + "\n"


def read_existing() -> list[list[str]]:
    if not OUT.exists():
        return []
    rows = []
    for line in OUT.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("number\t"):
            continue
        rows.append(line.split("\t"))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="写入 TSV")
    ap.add_argument("--check", action="store_true", help="只比对，不写盘")
    args = ap.parse_args()
    rows = build_rows(load_channels())
    print("frequency-need-verify: %d 行（tier3=%d / tier2 缺日期=%d / 其他=%d）" % (
        len(rows),
        sum(1 for r in rows if r[5] == "3"),
        sum(1 for r in rows if r[5] == "2"),
        sum(1 for r in rows if r[5] not in ("2", "3")),
    ))
    if args.check:
        existing = read_existing()
        if existing != rows:
            print("DIFF 清单与 channels.json 现算结果不一致：现有 %d 行，应为 %d 行" % (len(existing), len(rows)))
            if len(existing) == len(rows):
                for a, b in zip(existing, rows):
                    if a != b:
                        print("  首个差异：" + a[0] + " vs " + b[0])
                        break
            return 1
        print("OK 清单与 channels.json 一致")
        return 0
    if args.write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(render(rows), encoding="utf-8")
        print("wrote " + str(OUT.relative_to(ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())