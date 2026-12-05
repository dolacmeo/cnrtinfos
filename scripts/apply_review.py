#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""应用审核页面导出的批次字符串。

页面 `tools/review.html` 的「提交审核」（静态模式）会给出这样的文本：

    === CNRT-REVIEW v2 ===
    生成时间: 2026-12-01 19:40
    基线: 3f2a1c9d
    条数: 5
    摘要: 已审核 4 / 待补充 1 / 退回 0

    + channels 0000000001
    + logos 1100000009
    ! logos 3202000002 宽度 62px
    - vendors huawei
    === end ===

用法：
    python scripts/apply_review.py batch.txt          # 应用并重新生成页面
    python scripts/apply_review.py - --dry-run        # 从标准输入读，只看会改什么
    python scripts/apply_review.py batch.txt --no-regen --force

直写模式（tools/review-server.cmd）复用本文件的 apply_operations()，不需要批次文本。

操作符：+ 已审核 / ! 待补充 / ~ 需更换 / ? 存疑 / - 退回未审核（删除该条记录）；! ~ ? 都可带备注。
图标选择：行尾的 pick=<站点> 记在 state.json 的同一条目里（「用这张」＝候选站点），
不带 pick 的非「需更换」判定会清掉旧选择，「需更换」则沿用旧选择；采纳脚本见 apply_logo_alternates.py。
基线对不上说明页面不是最新的，默认拒绝对待，确有必要加 --force。
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "review" / "state.json"
GEN = ROOT / "scripts" / "gen_review.py"
SCHEMA = "cnrtinfos/review/v1"
OP_RE = re.compile(r"^(\S)\s+([a-z][a-z0-9_-]*)\s+(\S+)(?:\s+(.*))?$")
OPS = {"+": "approved", "!": "todo", "~": "replace", "?": "doubt", "-": "revert", "=": ""}
VALID_STATES = ("approved", "todo", "replace", "doubt")
KIND_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
PICK_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def load_state(path: Path = STATE) -> dict:
    if not path.exists():
        return {"schema": SCHEMA, "updated": "", "items": {}}
    doc = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict):
        raise ValueError(f"状态文件格式不正确: {path}")
    doc.setdefault("items", {})
    return doc


def save_state(path: Path, state: dict) -> None:
    """先写临时文件再原子替换，避免页面读到写了一半的 JSON。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def apply_operations(state_path: Path, operations, by: str = "dolacmeo", dry_run: bool = False):
    """按规范化操作列表更新审核状态。

    operations: [{"kind": "img", "id": "images/...", "state": "approved" | "" | ..., "note": ""}]
    可选 "pick": 图标选择（候选站点键，如 "guangbomi"）；空串表示清掉已有选择。
    返回 (stats, state, warnings)；state["items"] 已排序。state 为空表示退回未审核。
    """
    state = load_state(state_path)
    items = state.setdefault("items", {})
    stats = {"approved": 0, "todo": 0, "replace": 0, "doubt": 0, "reverted": 0, "picked": 0, "edited": 0}
    warnings = []
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    for o in operations:
        kind = str(o.get("kind") or "").strip()
        ident = str(o.get("id") or "").strip()
        new_state = str(o.get("state") or "").strip()
        pick_given = "pick" in o
        pick = str(o.get("pick") or "").strip()
        if pick_given and pick and not PICK_RE.match(pick):
            raise ValueError(f"图标选择不合法: {pick!r}")
        if not KIND_RE.match(kind):
            raise ValueError(f"资源类型不合法: {kind!r}")
        if not ident:
            raise ValueError("条目 id 不能为空")
        key = kind + ":" + ident
        clean_edits = None
        if o.get("edits") is not None:
            raw_edits = o["edits"]
            if not isinstance(raw_edits, dict):
                raise ValueError("edits 必须是对象")
            if len(raw_edits) > 30:
                raise ValueError("单条修订字段过多")
            clean_edits = {}
            for fk, fv in raw_edits.items():
                fk = str(fk).strip()
                fv = str(fv).strip()
                if not fk or len(fk) > 40:
                    raise ValueError(f"修订字段名不合法: {fk!r}")
                if len(fv) > 1000:
                    raise ValueError(f"修订值过长: {fk}")
                clean_edits[fk] = fv
        clean_choice = None
        if o.get("choice") is not None:
            clean_choice = str(o["choice"]).strip()
            if len(clean_choice) > 80:
                raise ValueError("判定值过长")
        has_extra = bool(clean_edits) or bool(clean_choice)
        if not new_state and not has_extra:
            if items.pop(key, None) is None:
                warnings.append(f"退回时该条本来就没有标记: {key}")
            stats["reverted"] += 1
            continue
        if new_state and new_state not in VALID_STATES:
            raise ValueError(f"未知状态: {new_state!r}")
        note = str(o.get("note") or "").strip()[:200]
        prev = items.get(key) or {}
        entry = {"state": new_state, "by": by, "at": stamp}
        if note:
            entry["note"] = note
        if clean_edits:
            entry["edits"] = clean_edits
        elif prev.get("edits"):
            entry["edits"] = prev["edits"]
        if clean_choice:
            entry["choice"] = clean_choice
        elif prev.get("choice"):
            entry["choice"] = prev["choice"]
        if pick_given:
            if pick:
                entry["pick"] = pick
        elif new_state == "replace" and prev.get("pick"):
            entry["pick"] = prev["pick"]
        items[key] = entry
        if new_state:
            stats[new_state] += 1
        if entry.get("pick"):
            stats["picked"] += 1
        if clean_edits:
            stats["edited"] += 1
    state["schema"] = SCHEMA
    state["updated"] = stamp
    state["items"] = dict(sorted(items.items()))
    if not dry_run:
        save_state(state_path, state)
    return stats, state, warnings


def base_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8] if path.exists() else "none"


def parse_batch(text: str):
    base = None
    ops = []
    errors = []
    for no, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith("===") or line.startswith("#"):
            continue
        if line.startswith("基线:"):
            base = line.split(":", 1)[1].strip()
            continue
        if line.split(":", 1)[0] in ("生成时间", "条数", "摘要"):
            continue
        if "\t" in line:
            parts = [p.strip() for p in line.split("\t")]
            if len(parts) < 3:
                errors.append(f"第 {no} 行无法解析: {line[:80]}")
                continue
            op, kind, ident = parts[0], parts[1], parts[2]
            note = parts[3] if len(parts) > 3 else ""
            extra = {}
            if len(parts) > 4 and parts[4]:
                try:
                    extra = json.loads(parts[4])
                    if not isinstance(extra, dict):
                        raise ValueError("附加字段必须是对象")
                except Exception:
                    errors.append(f"第 {no} 行附加字段不是合法 JSON")
                    continue
        else:
            m = OP_RE.match(line.strip())
            if not m:
                errors.append(f"第 {no} 行无法解析: {line[:80]}")
                continue
            op, kind, ident, note = m.group(1), m.group(2), m.group(3), (m.group(4) or "").strip()
            extra = {}
        if op not in OPS:
            errors.append(f"第 {no} 行操作符不合法: {op}")
            continue
        if not KIND_RE.match(kind):
            errors.append(f"第 {no} 行资源类型不合法: {kind}")
            continue
        pick = None
        if note.startswith("pick="):
            head, _, rest = note.partition(" ")
            pick = head[len("pick="):].strip()
            note = rest.strip()
        rec = {"op": op, "kind": kind, "id": ident, "note": note[:200]}
        if pick is not None:
            rec["pick"] = pick[:64]
        if "choice" in extra:
            rec["choice"] = str(extra["choice"])[:80]
        if "edits" in extra and isinstance(extra["edits"], dict):
            rec["edits"] = {str(k)[:40]: str(v)[:300] for k, v in extra["edits"].items()}
        ops.append(rec)
    return base, ops, errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("batch", help="批次文件路径，- 表示标准输入")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="忽略基线不一致")
    ap.add_argument("--no-regen", action="store_true")
    ap.add_argument("--by", default="dolacmeo", help="审核人，写进 state.json")
    ap.add_argument("--state", default=str(STATE), help="状态文件路径（默认 data/review/state.json；测试时可指向副本）")
    args = ap.parse_args()
    state_path = Path(args.state)

    text = sys.stdin.read() if args.batch == "-" else Path(args.batch).read_text(encoding="utf-8")
    base, raw_ops, errors = parse_batch(text)
    if errors:
        for e in errors:
            print("ERROR", e)
        return 1
    if not raw_ops:
        print("批次里没有可执行的操作")
        return 1

    current = base_of(state_path)
    if base and base not in ("none", current) and not args.force:
        print(f"ERROR 基线不一致：批次 {base} / 当前 {current}；页面可能已过期，重新生成后再提交，或加 --force")
        return 1

    operations = []
    for o in raw_ops:
        mapped = OPS[o["op"]]
        rec = {"kind": o["kind"], "id": o["id"],
               "state": "" if mapped in ("revert", "") else mapped, "note": o["note"]}
        if "pick" in o:
            rec["pick"] = o["pick"]
        if "choice" in o:
            rec["choice"] = o["choice"]
        if "edits" in o:
            rec["edits"] = o["edits"]
        operations.append(rec)

    stats, state, warnings = apply_operations(state_path, operations, args.by, dry_run=args.dry_run)
    for w in warnings:
        print("WARN", w)

    total = len(state.get("items") or {})
    summary = (f"已审核 {stats['approved']} / 待补充 {stats['todo']} / 需更换 {stats['replace']} / "
               f"存疑 {stats['doubt']} / 退回 {stats['reverted']} / 图标选择 {stats['picked']}，"
               f"清单内共 {total} 条标记")
    if args.dry_run:
        print("[dry-run]", summary)
        return 0
    print(summary)
    print("写出", state_path.as_posix())
    if not args.no_regen:
        subprocess.run([sys.executable, str(GEN)], check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
