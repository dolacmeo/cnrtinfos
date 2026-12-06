#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""采纳台标候选图：审核页选定的图标（state.json 的 pick）由本脚本落地。

候选图来自 images/channels/doubt/<台号>--<站点>.png，元数据在同目录 meta.tsv；
审核页 tools/review.html 把现有图与候选并排显示，可直接选图：

    「用这张」 → 该条 state=replace 并记下 pick=<站点>（写进 data/review/state.json）
    「用当前」 → 清掉 pick（该条若无其它问题即为 approved）

用法：
    python scripts/apply_logo_alternates.py             # 报告会采纳哪些（默认只读）
    python scripts/apply_logo_alternates.py --write     # 实际采纳并重新生成审核页
    python scripts/apply_logo_alternates.py --ids 0000000001,3100000001 --write

采纳动作：候选图覆盖 images/channels/raw/<台号>.png → 删除候选文件与 meta 行 →
把 channels.json 的 refs.logoSource 改成候选来源 URL → state.json 里该条改「已审核」并清 pick →
重新生成 tools/review.html。

兼容旧流程：没有记 pick、但被标成「需更换」的条目，若该台号只有一个候选，也会被采纳。
"""
import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import apply_review  # noqa: E402  (同目录脚本)

RAW = ROOT / "images" / "channels" / "raw"
ALT = ROOT / "images" / "channels" / "doubt"
META = ALT / "meta.tsv"
CHANNELS = ROOT / "data" / "channels" / "channels.json"
STATE = ROOT / "data" / "review" / "state.json"
GEN = ROOT / "scripts" / "gen_review.py"
REVIEW_PREFIX = "images/channels/raw/"
META_COLS = "number\tname\tsite\tsourceUrl\toursSize\taltSize\treason\tfetchedAt"


def read_meta():
    rows = []
    if not META.exists():
        return rows
    for line in META.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 6:
            rows.append(parts)
    return rows


def candidates(rows=None):
    """台号 -> [候选信息]；候选文件不存在的不算。"""
    out = {}
    for r in read_meta() if rows is None else rows:
        num, site = r[0].strip(), r[2].strip()
        if not site:
            continue
        path = ALT / (num + "--" + site + ".png")
        if not path.is_file():
            continue
        out.setdefault(num, []).append({
            "number": num,
            "site": site,
            "name": r[1].strip(),
            "source": r[3].strip(),
            "ours_size": r[4].strip(),
            "alt_size": r[5].strip(),
            "reason": r[6].strip() if len(r) > 6 else "",
            "path": path,
        })
    return out


def state_picks(state_path=STATE):
    """(picks, legacy)：picks = 台号 -> 站点；legacy = 只标了「需更换」没记 pick 的台号。"""
    path = Path(state_path)
    if not path.exists():
        return {}, set()
    doc = json.loads(path.read_text(encoding="utf-8"))
    picks, legacy = {}, set()
    for key, rec in (doc.get("items") or {}).items():
        if not key.startswith("img:" + REVIEW_PREFIX):
            continue
        num = key[len("img:" + REVIEW_PREFIX):]
        if num.endswith(".png"):
            num = num[:-4]
        rec = rec or {}
        if rec.get("pick"):
            picks[num] = rec["pick"]
        elif rec.get("state") == "replace":
            legacy.add(num)
    return picks, legacy


def plan_picks(state_path=STATE, ids=None):
    """(targets, skipped)：targets = 台号 -> 候选信息。"""
    picks, legacy = state_picks(state_path)
    cands = candidates()
    only = {x.strip() for x in ids} if ids else None
    targets, skipped = {}, []
    for num in sorted(set(picks) | legacy):
        if only is not None and num not in only:
            continue
        opts = cands.get(num) or []
        site = picks.get(num)
        if not opts:
            skipped.append(num + " 没有候选文件")
        elif site:
            hit = [c for c in opts if c["site"] == site]
            if hit:
                targets[num] = hit[0]
            else:
                skipped.append(num + " 候选 " + site + " 不在 meta.tsv")
        elif len(opts) == 1:
            targets[num] = opts[0]  # 兼容旧流程：标「需更换」即采纳唯一候选
        else:
            skipped.append("%s 有 %d 个候选但没记 pick" % (num, len(opts)))
    return targets, skipped


def adopt_picks(state_path=STATE, by="dolacmeo", ids=None, regen=True):
    """按 state.json 的 pick 采纳候选图。返回 {"adopted": [台号], "skipped": [说明]}。"""
    state_path = Path(state_path)
    targets, skipped = plan_picks(state_path, ids)
    if not targets:
        return {"adopted": [], "skipped": skipped}

    rows = read_meta()
    doc = json.loads(CHANNELS.read_text(encoding="utf-8"))
    by_number = {c["number"]: c for c in doc["channels"]}
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    adopted = []
    for num, alt in sorted(targets.items()):
        if not alt["path"].is_file():
            skipped.append(num + " 候选文件已不存在")
            continue
        target = RAW / (num + ".png")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(alt["path"], target)
        alt["path"].unlink()
        # 图标已确定：同台号其余未选中的候选图一并移除
        for stale in ALT.glob(num + "--*.png"):
            if stale.is_file():
                stale.unlink()
        adopted.append(num)
        ch = by_number.get(num)
        if ch is not None and alt["source"].startswith("http"):
            ch.setdefault("refs", {})["logoSource"] = alt["source"]
    if not adopted:
        return {"adopted": [], "skipped": skipped}

    CHANNELS.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    done = set(adopted)
    kept = [r for r in rows if r[0].strip() not in done]
    header = [l for l in META.read_text(encoding="utf-8").splitlines() if l.startswith("#")]
    body = ["\t".join(r) for r in kept]
    META.write_text("\n".join(header + [META_COLS] + body) + "\n", encoding="utf-8")

    state = apply_review.load_state(state_path)
    items = state.setdefault("items", {})
    for num in adopted:
        alt = targets[num]
        key = "img:" + REVIEW_PREFIX + num + ".png"
        prev = items.get(key) or {}
        note = "采用候选 · %s（%s）" % (alt["site"], alt["alt_size"])
        if prev.get("note") and prev["note"] not in note:
            note = note + "；" + prev["note"]
        items[key] = {"state": "approved", "by": by, "at": stamp, "note": note[:200]}
    state["updated"] = stamp
    state["items"] = dict(sorted(items.items()))
    apply_review.save_state(state_path, state)

    if regen:
        subprocess.run([sys.executable, str(GEN)], check=False)
    return {"adopted": adopted, "skipped": skipped}


def prune_settled(state_path=STATE):
    """删除图标已确定（img 条目已审核）的台号的候选图与 meta 行。返回 {channels, files, rows}。"""
    doc = json.loads(Path(state_path).read_text(encoding="utf-8"))
    items = doc.get("items") or {}
    settled = set()
    for key, rec in items.items():
        if not key.startswith("img:" + REVIEW_PREFIX):
            continue
        if (rec or {}).get("state") == "approved":
            num = key[len("img:" + REVIEW_PREFIX):]
            if num.endswith(".png"):
                num = num[:-4]
            settled.add(num)
    rows = read_meta()
    drop = [r for r in rows if r[0].strip() in settled]
    if not drop:
        return {"channels": 0, "files": 0, "rows": 0}
    kept = [r for r in rows if r[0].strip() not in settled]
    nums = {r[0].strip() for r in drop}
    files = 0
    for num in nums:
        for p in ALT.glob(num + "--*.png"):
            p.unlink()
            files += 1
    header = [l for l in META.read_text(encoding="utf-8").splitlines() if l.startswith("#")]
    body = ["\t".join(r) for r in kept]
    META.write_text("\n".join(header + [META_COLS] + body) + "\n", encoding="utf-8")
    return {"channels": len(nums), "files": files, "rows": len(drop)}


def main() -> int:
    ap = argparse.ArgumentParser(description="采纳审核页选定的台标候选图")
    ap.add_argument("--write", action="store_true", help="实际采纳（默认只报告）")
    ap.add_argument("--ids", help="只处理这些台号（逗号分隔）")
    ap.add_argument("--no-regen", action="store_true", help="不重新生成审核页")
    ap.add_argument("--prune", action="store_true", help="删除图标已确定台号的候选图")
    ap.add_argument("--by", default="dolacmeo", help="审核人，写进 state.json")
    ap.add_argument("--state", default=str(STATE), help="状态文件路径（默认 data/review/state.json）")
    args = ap.parse_args()

    if args.prune:
        res = prune_settled(Path(args.state))
        print("清理候选：%d 个台号 / %d 个文件 / %d 行 meta" % (res["channels"], res["files"], res["rows"]))
        if not args.no_regen:
            subprocess.run([sys.executable, str(GEN)], check=False)
            print("已重新生成 tools/review.html")
        return 0
    if not candidates():
        print("没有候选台标（images/channels/doubt/meta.tsv 不存在或为空）")
        return 0
    targets, skipped = plan_picks(Path(args.state), args.ids)
    for s in skipped:
        print("SKIP", s)
    if not targets:
        print("没有待采纳的候选图：先在审核页点「用这张」（或按旧流程标「需更换」）后提交。")
        return 0

    print("待采纳 %d 个：" % len(targets))
    for num, alt in sorted(targets.items()):
        print("  %s  %s  ← %s（%s → %s）" % (num, alt["name"] or num, alt["site"], alt["ours_size"], alt["alt_size"]))
    if not args.write:
        print("\n（只读模式；加 --write 才会覆盖 raw/ 并更新来源与状态）")
        return 0

    result = adopt_picks(Path(args.state), args.by, args.ids, regen=not args.no_regen)
    print("\n已采纳 %d 张：%s" % (len(result["adopted"]), ", ".join(result["adopted"])))
    for s in result["skipped"]:
        print("  SKIP", s)
    if not args.no_regen:
        print("已重新生成 tools/review.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
