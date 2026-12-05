#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把审核台记录的字段修订与判定落到真源数据。

审核页的详情弹窗可以把预定义字段改成新值（state.json 条目里的 edits），
候选池类目可以单选判定（choice）。本脚本负责二次落地：

    python scripts/apply_review_edits.py --dry-run   # 只看会改什么
    python scripts/apply_review_edits.py --write     # 写回真源并重建

支持的类目：
    channel      channels.json        name / category / level / status
    alias        aliases.curated.tsv  alias / source
    freq         frequencies.tsv      value / city / sourceTier / updatedAt / source
    reg          regulations/index.json  status / title
    model        devices/models.json  cpu / evidenceLevel
    site         websites/websites.json  license / ownership
    cand_*       data/review/decisions.tsv  choice（只记判定，不改候选源文件）

写回后自动跑 build.py 与 validate.py；任一失败则恢复原文件并返回 1。
成功后清除 state.json 里的 edits/choice，并在 note 里追加「已应用修订」。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "review" / "state.json"
DECISIONS = ROOT / "data" / "review" / "decisions.tsv"

LEVEL_BY_CN = {"央级": "central", "省级": "province", "市级": "city", "县级": "county"}
CATEGORY_CN = {
    "general": "综合", "news": "新闻", "sports": "体育", "movie": "影视", "kids": "少儿",
    "education": "教育", "business": "财经", "science": "科普", "culture": "文化",
    "agriculture": "农业", "shopping": "购物", "paid": "付费", "other": "其他",
    "traffic": "交通", "music": "音乐", "life": "生活", "elder": "老年", "ethnic": "民族",
}
CATEGORY_BY_CN = {v: k for k, v in CATEGORY_CN.items()}
FREQ_HEADER_KEYS = {"number": 0, "band": 1, "value": 2, "unit": 3, "city": 4,
                    "source": 5, "note": 6, "updatedAt": 7, "sourceTier": 8}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump_json(path: Path, doc) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def load_state(path: Path):
    if not path.exists():
        return {"items": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(path: Path, doc) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def plan_edits(state):
    """返回 [(kind, id, edits, choice, entry_key)] 以及无法识别的项。"""
    todo = []
    for key, entry in (state.get("items") or {}).items():
        if not isinstance(entry, dict):
            continue
        edits = entry.get("edits") or {}
        choice = entry.get("choice") or ""
        if not edits and not choice:
            continue
        kind, _, ident = key.partition(":")
        todo.append((kind, ident, dict(edits), choice, key))
    return todo


def apply_channel(edits, ident, channels):
    for ch in channels:
        if ch.get("number") != ident:
            continue
        if "name" in edits:
            ch["name"] = edits["name"]
        if "mediaType" in edits:
            ch["mediaType"] = {"电视": "tv", "广播": "radio"}.get(edits["mediaType"], ch.get("mediaType"))
        if "category" in edits:
            val = CATEGORY_BY_CN.get(edits["category"])
            if not val:
                raise ValueError("未知分类: " + edits["category"])
            ch["category"] = val
        if "level" in edits:
            val = LEVEL_BY_CN.get(edits["level"])
            if not val:
                raise ValueError("未知层级: " + edits["level"])
            ch["level"] = val
        if "province" in edits:
            ch.setdefault("region", {})["province"] = edits["province"]
        if "license" in edits:
            ch["license"] = edits["license"] or None
        if "status" in edits:
            ch["status"] = edits["status"]
        if "logoSource" in edits:
            ch.setdefault("refs", {})["logoSource"] = edits["logoSource"]
        return True
    return False


def _tsv_update(path: Path, match_fn, mutate):
    lines = path.read_text(encoding="utf-8").splitlines()
    hit = False
    for i, line in enumerate(lines):
        if not line or line.startswith("#"):
            continue
        cols = line.split("\t")
        if match_fn(cols):
            mutate(cols)
            lines[i] = "\t".join(cols)
            hit = True
    if hit:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return hit


def apply_freq(edits, ident, path: Path):
    parts = ident.split("|")
    if len(parts) < 4:
        raise ValueError("频率 id 格式不对: " + ident)
    number, band, value, city = parts[0], parts[1], parts[2], parts[3]

    def mut(cols):
        if len(cols) < 9:
            cols.extend([""] * (9 - len(cols)))
        if "band" in edits:
            cols[1] = edits["band"]
        if "value" in edits:
            cols[2] = re.sub(r"[^0-9.]", "", edits["value"]) or cols[2]
        if "unit" in edits:
            cols[3] = edits["unit"]
        if "city" in edits:
            cols[4] = edits["city"]
        if "source" in edits:
            cols[5] = edits["source"]
        if "note" in edits:
            cols[6] = edits["note"]
        if "updatedAt" in edits:
            cols[7] = edits["updatedAt"]
        if "sourceTier" in edits:
            cols[8] = edits["sourceTier"]

    return _tsv_update(path, lambda c: len(c) > 4 and c[0] == number and c[1] == band
                       and c[2] == value and c[4] == city, mut)


def apply_model(edits, ident, doc):
    for m in doc.get("models") or []:
        if m.get("id") != ident:
            continue
        hw = m.setdefault("hardware", {})
        sysd = m.setdefault("system", {})
        for key in ("brandName", "model", "releaseDate", "productionPeriod", "notes"):
            if key in edits:
                m[key] = edits[key] or None
        if "type" in edits:
            rev = {"IPTV": "iptv", "OTT": "ott", "有线": "cable", "转换器": "converter"}
            m["type"] = rev.get(edits["type"], m.get("type"))
        if "carriers" in edits:
            m["carriers"] = [x.strip() for x in edits["carriers"].split(",") if x.strip()]
        if "os" in edits:
            sysd["os"] = edits["os"] or None
        if "osVersion" in edits:
            sysd["version"] = edits["osVersion"] or None
        for key in ("cpu", "cpuCores", "gpu", "ram", "rom", "wifi", "ethernet"):
            if key in edits:
                hw[key] = edits[key] or None
        if "evidenceLevel" in edits:
            m["evidenceLevel"] = edits["evidenceLevel"]
        if "confidence" in edits:
            m["confidence"] = edits["confidence"]
        if "dataCompleteness" in edits:
            try:
                m["dataCompleteness"] = int(edits["dataCompleteness"] or 0)
            except ValueError:
                pass
        return True
    return False


def apply_brand(edits, ident, doc):
    for b in doc.get("brands") or []:
        if b.get("code") != ident:
            continue
        for key in ("name", "nameEn", "fullName", "type", "carrier", "website", "logo"):
            if key in edits:
                b[key] = edits[key] or None
        return True
    return False


def apply_site(edits, ident, doc):
    for s in doc.get("sites") or []:
        if s.get("id") != ident:
            continue
        for key in ("name", "domain", "url", "company", "description", "ownership", "logoSource"):
            if key in edits:
                s[key] = edits[key] or None
        if "types" in edits:
            s["types"] = [x.strip() for x in edits["types"].split("/") if x.strip()]
        if "license" in edits:
            s.setdefault("networkLicense", {})["no"] = edits["license"]
        return True
    return False


def apply_alias(edits, ident, path: Path):
    number, _, alias = ident.partition("|")

    def mut(cols):
        if len(cols) < 4:
            cols.extend([""] * (4 - len(cols)))
        if "alias" in edits:
            cols[1] = edits["alias"]
        if "source" in edits:
            cols[2] = edits["source"]
        if "note" in edits:
            cols[3] = edits["note"]

    return _tsv_update(path, lambda c: len(c) >= 3 and c[0] == number and c[1] == alias, mut)


def apply_alt(edits, ident, path: Path):
    number, _, site = ident.partition("|")

    def mut(cols):
        if len(cols) < 7:
            cols.extend([""] * (7 - len(cols)))
        if "source" in edits:
            cols[3] = edits["source"]
        if "reason" in edits:
            cols[6] = edits["reason"]

    return _tsv_update(path, lambda c: len(c) >= 4 and c[0] == number and c[2] == site, mut)


def apply_img(edits, ident, channels):
    m = re.match(r"images/channels/raw/(\d+)\.png$", ident)
    if not m or "source" not in edits:
        return False
    for ch in channels:
        if ch.get("number") == m.group(1):
            ch.setdefault("refs", {})["logoSource"] = edits["source"]
            return True
    return False


def append_decisions(items):
    rows = []
    existing = {}
    if DECISIONS.exists():
        for line in DECISIONS.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            cols = line.split("\t")
            if len(cols) >= 2:
                existing[(cols[0], cols[1])] = line
    for kind, ident, choice, note, by, at in items:
        existing[(kind, ident)] = "\t".join([kind, ident, choice, note, by, at])
    DECISIONS.parent.mkdir(parents=True, exist_ok=True)
    body = ["# 审核台候选判定（由 apply_review_edits.py 写入）：kind\tid\tchoice\tnote\tby\tat"]
    for key in sorted(existing):
        body.append(existing[key])
    DECISIONS.write_text("\n".join(body) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default=str(STATE))
    ap.add_argument("--write", action="store_true", help="真正写回；缺省只打印计划")
    ap.add_argument("--dry-run", action="store_true", help="只打印计划（默认行为，显式传入时同样不写盘）")
    args = ap.parse_args()
    state_path = Path(args.state)
    state = load_state(state_path)
    todo = plan_edits(state)
    if not todo:
        print("没有待应用的修订或判定")
        return 0

    channels_doc = load_json(ROOT / "data" / "channels" / "channels.json")
    models_doc = load_json(ROOT / "data" / "devices" / "models.json")
    brands_doc = load_json(ROOT / "data" / "devices" / "brands.json")
    sites_doc = load_json(ROOT / "data" / "websites" / "websites.json")
    regs_doc = load_json(ROOT / "data" / "regulations" / "index.json")
    backups = {}
    changed = []
    decisions = []

    def backup(path: Path):
        if path not in backups:
            backups[path] = path.read_bytes()

    for kind, ident, edits, choice, key in todo:
        label = kind + ":" + ident
        if kind == "channel":
            ok = apply_channel(edits, ident, channels_doc.get("channels") or [])
            if ok:
                changed.append((ROOT / "data" / "channels" / "channels.json", channels_doc))
        elif kind == "freq":
            path = ROOT / "data" / "channels" / "frequencies.tsv"
            backup(path)
            ok = apply_freq(edits, ident, path)
            if ok:
                changed.append((path, None))
        elif kind == "reg":
            ok = apply_reg(edits, ident, regs_doc)
            if ok:
                changed.append((ROOT / "data" / "regulations" / "index.json", regs_doc))
        elif kind == "model":
            ok = apply_model(edits, ident, models_doc)
            if ok:
                changed.append((ROOT / "data" / "devices" / "models.json", models_doc))
        elif kind == "site":
            ok = apply_site(edits, ident, sites_doc)
            if ok:
                changed.append((ROOT / "data" / "websites" / "websites.json", sites_doc))
        elif kind == "alias":
            path = ROOT / "data" / "channels" / "aliases.curated.tsv"
            backup(path)
            ok = apply_alias(edits, ident, path)
            if ok:
                changed.append((path, None))
        elif kind == "brand":
            ok = apply_brand(edits, ident, brands_doc)
            if ok:
                changed.append((ROOT / "data" / "devices" / "brands.json", brands_doc))
        elif kind == "alt":
            path = ROOT / "images" / "channels" / "alternates" / "meta.tsv"
            backup(path)
            ok = apply_alt(edits, ident, path)
            if ok:
                changed.append((path, None))
        elif kind == "img":
            ok = apply_img(edits, ident, channels_doc.get("channels") or [])
            if ok:
                changed.append((ROOT / "data" / "channels" / "channels.json", channels_doc))
        elif kind.startswith("cand_"):
            if choice:
                decisions.append((kind, ident, choice, state["items"][key].get("note", ""),
                                  state["items"][key].get("by", ""), state["items"][key].get("at", "")))
        else:
            print("SKIP 不支持的类目:", label)

    for path, doc in changed:
        if doc is not None:
            backup(path)

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    print("计划：修订 %d 条 / 判定 %d 条 / 涉及文件 %d 个" % (
        sum(1 for x in todo if x[2]), len(decisions), len(changed) + (1 if decisions else 0)))
    for kind, ident, edits, choice, key in todo:
        detail = []
        if edits:
            detail.append("edits=" + json.dumps(edits, ensure_ascii=False))
        if choice:
            detail.append("choice=" + choice)
        print("  " + kind + " " + ident + "  " + "  ".join(detail))

    if not args.write:
        print("（dry-run，未写任何文件；加 --write 落地）")
        return 0

    if decisions:
        append_decisions(decisions)
    for path, doc in changed:
        if doc is not None:
            dump_json(path, doc)

    for script in ("scripts/build.py", "scripts/validate.py"):
        proc = subprocess.run([sys.executable, str(ROOT / script)], cwd=str(ROOT),
                              capture_output=True, text=True)
        if proc.returncode != 0:
            print("ERROR " + script + " 失败，恢复原文件")
            for path, data in backups.items():
                path.write_bytes(data)
            if decisions and DECISIONS.exists():
                pass
            print((proc.stdout or "")[-800:])
            print((proc.stderr or "")[-800:])
            return 1

    items = state.get("items") or {}
    for kind, ident, edits, choice, key in todo:
        entry = items.get(key)
        if not entry:
            continue
        entry.pop("edits", None)
        entry.pop("choice", None)
        note = entry.get("note", "")
        entry["note"] = (note + "；" if note else "") + "已应用修订 " + stamp
        if kind == "alias":
            items.pop(key, None)
    save_state(state_path, state)

    subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_review.py")], cwd=str(ROOT), check=False)
    print("已应用：修订 %d 条 / 判定 %d 条 / 文件 %d 个" % (
        sum(1 for x in todo if x[2]), len(decisions), len(changed)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
