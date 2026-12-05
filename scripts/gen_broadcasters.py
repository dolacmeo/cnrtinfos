#!/usr/bin/env python3
"""播出机构表生成：data/cnnrta/<月>.json -> data/channels/broadcasters.json。

prefecture 段 = 地级以上持证台（386）+ 教育电视台（25）= 411 家；
TvCount / RadioCount 取总局名录原文的「广播频率」「电视频道」统计列，
没有解析出来的节目条数不等于统计列——**统计列才是权威**（宿州广播原文只列 2 条、
统计列写 3 条，属于源表自身的偏差，照抄统计列）。

用法：
    python scripts/gen_broadcasters.py                  # 生成/覆盖
    python scripts/gen_broadcasters.py --check          # 只比对
    python scripts/gen_broadcasters.py --month 2026-09  # 指定月份快照
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAP_DIR = ROOT / "data" / "cnnrta"
OUT = ROOT / "data" / "channels" / "broadcasters.json"
SCHEMA_ID = "cnrtinfos/broadcasters/v1"


def build(month: str) -> dict:
    snap = json.loads((SNAP_DIR / ("%s.json" % month)).read_text(encoding="utf-8"))
    prefecture = [{
        "Province": e["prov"],
        "Level": e["level"],
        "Name": e["name"],
        "License": e["license"],
        "TvCount": e.get("tvCount") if e.get("tvCount") is not None else len(e["tv"]) + len(e.get("tvOverseas") or []),
        "RadioCount": e.get("radioCount") if e.get("radioCount") is not None else len(e["radio"]),
    } for e in snap["prefecture"]]
    prefecture += [{
        "Province": e["prov"],
        "Level": e["level"],
        "Name": e["name"],
        "License": e["license"],
        "TvCount": e.get("tvCount") if e.get("tvCount") is not None else len(e["tv"]),
        "RadioCount": 0,
    } for e in snap["education"]]
    county = [{"Province": e["prov"], "Name": e["name"], "License": e["license"]} for e in snap["county"]]
    mobile = [{"Owner": e["owner"], "Name": e["name"], "CallSign": e["callSign"]} for e in snap["mobile"]]
    return {"schema": SCHEMA_ID, "prefecture": prefecture, "county": county, "mobile": mobile}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default=None, help="快照月份；缺省取最新快照")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.month is None:
        months = sorted(p.stem for p in SNAP_DIR.glob("*.json"))
        if not months:
            print("data/cnnrta/ 下没有快照")
            return 1
        args.month = months[-1]
    doc = build(args.month)
    print("broadcasters: prefecture=%d county=%d mobile=%d" % (
        len(doc["prefecture"]), len(doc["county"]), len(doc["mobile"])))
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != text:
            print("DIFF %s 与快照不一致" % OUT.relative_to(ROOT))
            return 1
        print("OK broadcasters.json 与快照一致")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print("wrote %s" % OUT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
