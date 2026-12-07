#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文档统计：打印 README / TODO / docs 里要引用的权威数字（文档数字以这里为准）。

只读 dist/ 与 data/，不写盘、不联网。数据变了先跑 build.py / build_web.py，再跑它回填文档；
README 的「数字以 dist stats 为准」即指本脚本的输出。

用法：
    python scripts/doc_stats.py           # 打印 Markdown 表
    python scripts/doc_stats.py --json    # 机器可读
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def numbers() -> dict:
    full = load(DIST / "cnrtinfos.json")
    channels = full["channels"]
    tv = [c for c in channels if c.get("mediaType") == "tv"]
    radio = [c for c in channels if c.get("mediaType") == "radio"]
    raw = ROOT / "images" / "channels" / "raw"
    present = {p.stem for p in raw.glob("*.png")} | {p.stem for p in raw.glob("*.svg")}
    with_logo = [c for c in channels if c["number"] in present]
    with_freq = [c for c in radio if c.get("frequencies")]
    tiers = collections.Counter((c.get("refs") or {}).get("frequencySourceTier") for c in with_freq)
    devices = load(DIST / "devices.json")
    websites = load(DIST / "websites.json")
    return {
        "generatedAt": full.get("generatedAt"),
        "channels": len(channels),
        "tv": len(tv),
        "radio": len(radio),
        "active": sum(1 for c in channels if c.get("status") == "active"),
        "closed": sum(1 for c in channels if c.get("status") == "closed"),
        "levels": dict(collections.Counter(c.get("level") for c in channels)),
        "hmt": sum(1 for c in channels if str(c.get("number", ""))[:6] in ("710000", "810000", "820000")),
        "aliases": sum(1 for c in channels if c.get("aliases")),
        "aliasEntries": sum(len(c.get("aliases") or []) for c in channels),
        "nrtaCode": sum(1 for c in channels if (c.get("refs") or {}).get("nrtaCode")),
        "licenseMissing": sum(1 for c in channels if c.get("license") is None),
        "logos": len(with_logo),
        "logoMissing": len(channels) - len(with_logo),
        "logoRate": round(len(with_logo) * 100.0 / len(channels), 2) if channels else 0.0,
        "logosTv": sum(1 for c in with_logo if c.get("mediaType") == "tv"),
        "logosRadio": sum(1 for c in with_logo if c.get("mediaType") == "radio"),
        "svgLogos": sum(1 for c in with_logo if (raw / (c["number"] + ".svg")).is_file()),
        "frequencies": len(with_freq),
        "frequencyEntries": sum(len(c.get("frequencies") or []) for c in radio),
        "frequencyMissing": len(radio) - len(with_freq),
        "frequencyTiers": {str(k): v for k, v in sorted(tiers.items(), key=lambda x: str(x[0]))},
        "quality": {("unknown" if k is None else k): v for k, v in
                    collections.Counter((c.get("quality") or {}).get("max") for c in tv).items()},
        "devices": devices["stats"],
        "deviceDetail": devices["detail"]["stats"],
        "websites": websites["stats"],
        "regulations": len(load(ROOT / "data" / "regulations" / "index.json").get("items") or []),
    }


def rows(stats: dict) -> list:
    freq = stats["frequencyEntries"]
    return [
        ("频道记录", "%s（电视 %s + 广播 %s）" % (f(stats["channels"]), f(stats["tv"]), f(stats["radio"]))),
        ("在播 / 已停播", "%s / %s" % (f(stats["active"]), f(stats["closed"]))),
        ("台标 raw", "%s（电视 %s / 广播 %s，SVG %s）" % (
            f(stats["logos"]), f(stats["logosTv"]), f(stats["logosRadio"]), f(stats["svgLogos"]))),
        ("台标缺口", "%s" % f(stats["logoMissing"])),
        ("台标覆盖率", "%.2f%%" % stats["logoRate"]),
        ("广播频率", "%s 个频道 / %s 条（缺 %s 个频道）" % (
            f(stats["frequencies"]), f(freq), f(stats["frequencyMissing"]))),
        ("频率来源层级", " / ".join("%s=%s" % (k, f(v)) for k, v in stats["frequencyTiers"].items())),
        ("别名", "%s 个频道 / %s 条" % (f(stats["aliases"]), f(stats["aliasEntries"]))),
        ("国标码 nrtaCode", "%s 条" % f(stats["nrtaCode"])),
        ("持证号缺失", "%s 条" % f(stats["licenseMissing"])),
        ("港澳台", "%s 条" % f(stats["hmt"])),
        ("设备品牌 / 型号", "%s / %s（机型详情 %s 品牌 / %s 机型 / %s 图）" % (
            f(stats["devices"]["brands"]), f(stats["devices"]["models"]),
            f(stats["deviceDetail"]["brands"]), f(stats["deviceDetail"]["models"]),
            f(stats["deviceDetail"]["withImages"]))),
        ("网站目录", "%s 个站点" % f(stats["websites"]["sites"])),
        ("用户端法规", "%s 份" % f(stats["regulations"])),
    ]


def f(value) -> str:
    return "{:,}".format(value) if isinstance(value, int) else str(value)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()
    stats = numbers()
    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    print("| 指标 | 数值 |")
    print("|---|---|")
    for label, value in rows(stats):
        print("| %s | %s |" % (label, value))
    print()
    print("数据日期：%s；文档里的统计数字以本表为准。" % stats["generatedAt"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
