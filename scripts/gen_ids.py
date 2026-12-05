#!/usr/bin/env python3
"""频道 id 生成与审计。规则见 docs/id-spec.md。

生成规则（按顺序）：
    1. 名称含拉丁缩写 → 缩写小写 + 紧跟的号码（"+" 写作 plus）
       CCTV-4 → cctv4、CCTV-5+ → cctv5plus、CCTV-4K → cctv4k
    2. 官方有固定英文名的走 OVERRIDES 表（CGTN 纪录 → cgtndocumentary）
    3. 纯中文 → 拼音首字母（括号内容不参与）
    4. 撞名 → 追加 -<6位区划>；再撞 → 追加 3 位编号
    5. data/channels/id-pinned.txt 里列出的 id 是人工固定值，永不重新生成

用法：
    python scripts/gen_ids.py --audit            # 校验现有 id 与规则是否一致（CI 用）
    python scripts/gen_ids.py --suggest "北京文旅频道" --gb 110000
    python scripts/gen_ids.py --suggest "北京文旅频道" --gb 110000 --max 3
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANNELS = ROOT / "data" / "channels" / "channels.json"
PINNED = ROOT / "data" / "channels" / "id-pinned.txt"
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.[a-z]{2,5}$")

# 官方英文名固定译法；改这里要同步 docs/id-spec.md
OVERRIDES = {
    "CCTV-4 中文国际（亚洲）": "cctv4",
    "CCTV-4 中文国际（欧洲）": "cctv4europe",
    "CCTV-4 中文国际（美洲）": "cctv4america",
    "CCTV-戏曲（境外）": "cctvoperaoverseas",
    "CCTV-中国电影": "cctvchinafilm",
    "CGTN 纪录": "cgtndocumentary",
    "CGTN 西班牙语": "cgtnspanish",
    "CGTN 法语": "cgtnfrench",
    "CGTN 俄语": "cgtnrussian",
    "CGTN 阿拉伯语": "cgtnarabic",
}


def initials(text: str) -> str:
    try:
        from pypinyin import lazy_pinyin, Style
    except ModuleNotFoundError:
        sys.exit("需要 pypinyin：pip install -r requirements.txt")
    return "".join(lazy_pinyin(text, style=Style.FIRST_LETTER, errors="ignore")).lower()


def base_slug(name: str) -> str:
    bare = re.sub(r"[（(].*?[）)]", "", name).strip()
    if bare in OVERRIDES or name in OVERRIDES:
        return OVERRIDES.get(name) or OVERRIDES[bare]
    m = re.match(r"([A-Za-z]{2,})[\s\-]?(\d+)?([A-Za-z]*)\s*([+＋])?", bare)
    if m:
        out = m.group(1).lower() + (m.group(2) or "") + (m.group(3) or "").lower()
        if m.group(4):
            out += "plus"
        return out
    return initials(bare)


def candidates(ch: dict) -> list:
    """按规则给出候选 id，靠前者优先。"""
    base = base_slug(ch.get("name", ""))
    gb = (ch.get("region") or {}).get("gb") or ch.get("gb") or ""
    num = ch.get("number", "")
    out = [f"{base}.cn"]
    if gb:
        out.append(f"{base}-{gb}.cn")
    if num:
        out.append(f"{base}-{gb}-{num[7:]}.cn")
    return out


def load_channels() -> list:
    return json.loads(CHANNELS.read_text(encoding="utf-8"))["channels"]


def load_pinned() -> set:
    if not PINNED.exists():
        return set()
    lines = PINNED.read_text(encoding="utf-8").splitlines()
    return {ln.strip() for ln in lines if ln.strip() and not ln.startswith("#")}


def assign(channels: list, pinned: set) -> dict:
    """按台号顺序复现一遍分配，返回 number -> 期望 id。"""
    used = set(pinned)
    expected = {}
    for ch in sorted(channels, key=lambda c: c["number"]):
        if ch["id"] in pinned:
            expected[ch["number"]] = ch["id"]
            continue
        for cand in candidates(ch):
            if cand not in used:
                used.add(cand)
                expected[ch["number"]] = cand
                break
        else:
            expected[ch["number"]] = None
    return expected


def audit() -> int:
    channels = load_channels()
    pinned = load_pinned()
    problems = []
    ids = [c["id"] for c in channels]
    if len(set(ids)) != len(ids):
        dup = sorted({i for i in ids if ids.count(i) > 1})
        problems.append(f"id 重复: {dup[:5]}")
    for c in channels:
        if not ID_RE.match(c["id"]):
            problems.append(f"id 不合规: {c['id']!r} ({c['name']})")
    missing_pinned = pinned - set(ids)
    if missing_pinned:
        problems.append(f"id-pinned.txt 有 {len(missing_pinned)} 条已不在数据中: {sorted(missing_pinned)[:3]}")
    expected = assign(channels, pinned)
    drift = [(c["number"], c["id"], expected.get(c["number"]), c["name"])
             for c in channels if expected.get(c["number"]) != c["id"]]
    for num, actual, want, name in drift[:20]:
        problems.append(f"id 与规则不一致: {name} ({num}) 现为 {actual}，按规则应为 {want}")
    if len(drift) > 20:
        problems.append(f"... 另有 {len(drift) - 20} 条同类问题")
    derived = sum(1 for c in channels if c["id"] not in pinned)
    print(f"audit: {len(channels)} 条频道，人工固定 {len(pinned)} 条，按规则生成 {derived} 条")
    for p in problems:
        print(f"ERROR {p}")
    print("done:", "clean" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


def suggest(name: str, gb: str, number: str, limit: int) -> int:
    channels = load_channels()
    used = {c["id"] for c in channels} | load_pinned()
    fake = {"name": name, "region": {"gb": gb}, "number": number or "0000000000"}
    alts = [c for c in candidates(fake) if c not in used][:limit]
    if not alts:
        print("没有可用候选，需要人工指定", file=sys.stderr)
        return 1
    for a in alts:
        print(a)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", action="store_true")
    ap.add_argument("--suggest")
    ap.add_argument("--gb", default="")
    ap.add_argument("--number", default="")
    ap.add_argument("--max", type=int, default=1)
    args = ap.parse_args()
    if args.suggest:
        return suggest(args.suggest, args.gb, args.number, args.max)
    return audit()


if __name__ == "__main__":
    sys.exit(main())
