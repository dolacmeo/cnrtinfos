#!/usr/bin/env python3
"""频道别名生成：名称规则派生（derived）+ 网络/人工来源（curated）合并。

用法：
    python scripts/gen_aliases.py --report      # 只统计，不写文件
    python scripts/gen_aliases.py --write       # 写入 data/channels/channels.json
    python scripts/gen_aliases.py --check       # 校验 channels.json 是否与生成器一致
    python scripts/gen_aliases.py --sample 20   # 打印派生别名抽样，供人工抽检

来源标记（写在频道 refs.aliasSource）：
    derived  别名全部由名称规则派生
    curated  别名来自人工修订/网络来源（含历史人工别名）
    mixed    同一频道同时含派生与人工/网络别名
refs.aliasRefs 记录 curated 别名的来源 URL（键=别名，值=URL）。

派生规则（保守，不跨地域简写，避免把「北京文艺频道」推成全国通用的「文艺频道」）：
    1. XX新闻综合频道 -> XX综合频道
    2. XX新闻综合广播 -> XX综合广播、XX新闻综合
    3. XX广播频道     -> XX（去掉重复的「广播频道」）
    4. XX广播         -> XX（去掉「广播」）
 频道后缀已被 name_norm.normalize 归一化掉，因此不再重复派生「XX」形式。

数据源：
    data/channels/channels.json        频道真源（只改这个）
    data/channels/aliases.curated.tsv  网络/人工别名表（number / alias / source / note）
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANNELS = ROOT / "data" / "channels" / "channels.json"
CURATED = ROOT / "data" / "channels" / "aliases.curated.tsv"

SOURCE_DERIVED = "derived"
SOURCE_CURATED = "curated"
SOURCE_MIXED = "mixed"

# 分辨率写法：名称不带、别名带（HD / 4K / 超清…）时按别名保留，不按冗余跳过
# （docs/decisions.md §11，2026-12-24 维护者决定：名称不写分辨率，带分辨率的写法算别名）。
RESOLUTION = re.compile(r"(?i)(hd|sd|4k|8k|高清|超清|标清|超高清)")

# 归一化规则集中在 name_norm.py（4K/8K 品牌号尤其重要）。
sys.path.insert(0, str(ROOT / "scripts"))
from name_norm import normalize  # noqa: E402


def derived_candidates(ch: dict) -> list[tuple[str, str]]:
    """返回 (别名, 规则名)。只做后缀形态等价，不做跨地域简写。"""
    name = ch["name"]
    out: list[tuple[str, str]] = []

    def add(alias: str, rule: str) -> None:
        if len(alias) >= 2 and alias != name:
            out.append((alias, rule))

    if name.endswith("新闻综合频道"):
        prefix = name[:-6]
        add(prefix + "综合频道", "news-zonghe-tv")
    elif name.endswith("新闻综合广播"):
        prefix = name[:-6]
        add(prefix + "综合广播", "news-zonghe-radio")
        add(prefix + "新闻综合", "news-zonghe-short")
    elif name.endswith("广播频道"):
        add(name[:-4], "double-suffix")
    elif name.endswith("广播"):
        add(name[:-2], "drop-broadcast")
    # 仅去掉「频道」与 name_norm 归一化结果相同，不产生新别名。
    return out


def load_payload() -> dict:
    return json.loads(CHANNELS.read_text(encoding="utf-8"))


def load_curated() -> dict[str, list[tuple[str, str, str]]]:
    """number -> [(alias, source_url, note)]。文件缺失时返回空表。"""
    if not CURATED.exists():
        return {}
    table: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for lineno, raw in enumerate(CURATED.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cols = line.split("\t")
        if len(cols) < 2:
            raise SystemExit(f"{CURATED}:{lineno}: 至少需要 number 与 alias 两列")
        number, alias = cols[0].strip(), cols[1].strip()
        url = cols[2].strip() if len(cols) > 2 else ""
        note = cols[3].strip() if len(cols) > 3 else ""
        if not re.fullmatch(r"\d{10}", number):
            raise SystemExit(f"{CURATED}:{lineno}: number 必须是 10 位台号：{number!r}")
        if not alias:
            raise SystemExit(f"{CURATED}:{lineno}: alias 为空")
        table[number].append((alias, url, note))
    return table


def build(channels: list[dict], curated: dict[str, list[tuple[str, str, str]]]):
    """在 channels 上就地生成别名，返回统计与冲突清单。"""
    stats: Counter = Counter()
    conflicts: list[tuple[str, str, str, str, str]] = []
    samples: list[tuple[str, str, str, str]] = []

    # 归一化名称占用表：mediaType -> key -> 台号集合。
    occupied: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for ch in channels:
        for text in [ch["name"], *(ch.get("aliases") or [])]:
            key = normalize(text)
            if key:
                occupied[ch["mediaType"]][key].add(ch["number"])

    before_aliases = sum(len(ch.get("aliases") or []) for ch in channels)

    for ch in channels:
        number = ch["number"]
        media = ch["mediaType"]
        name = ch["name"]
        aliases = list(ch.get("aliases") or [])
        refs = ch.setdefault("refs", {})
        previous = refs.get("aliasSource")
        # 没有 aliasSource 的历史别名按人工来源处理（docs/sources.md 记载为人工修订）。
        has_curated = previous in (SOURCE_CURATED, SOURCE_MIXED) or (
            previous is None and bool(aliases)
        )
        has_derived = previous in (SOURCE_DERIVED, SOURCE_MIXED)
        alias_refs = dict(refs.get("aliasRefs") or {})

        def keys_of_current() -> set[str]:
            return {normalize(a) for a in aliases if normalize(a)}

        # 1) 网络/人工别名：优先入库。
        for alias, url, _note in curated.get(number, []):
            key = normalize(alias)
            if not key or alias == name:
                continue
            if alias in aliases:
                has_curated = True
                stats["curated_existing"] += 1
                if url:
                    alias_refs[alias] = url
                continue
            owners = occupied[media][key]
            if owners and owners != {number}:
                conflicts.append((number, name, alias, "curated", ",".join(sorted(owners))))
                stats["curated_conflict"] += 1
                continue
            if key == normalize(name) or key in keys_of_current():
                if not (RESOLUTION.search(alias) and not RESOLUTION.search(name)):
                    stats["curated_redundant"] += 1
                    continue
            aliases.append(alias)
            occupied[media][key].add(number)
            has_curated = True
            stats["curated_added"] += 1
            if url:
                alias_refs[alias] = url

        # 2) 名称规则派生。
        for alias, rule in derived_candidates(ch):
            key = normalize(alias)
            if not key:
                continue
            if alias in aliases:
                if has_derived:
                    stats["derived_existing"] += 1
                continue
            if key == normalize(name) or key in keys_of_current():
                continue
            owners = occupied[media][key]
            if owners and owners != {number}:
                conflicts.append((number, name, alias, rule, ",".join(sorted(owners))))
                stats["derived_conflict"] += 1
                continue
            aliases.append(alias)
            occupied[media][key].add(number)
            has_derived = True
            stats["derived_added"] += 1
            stats[f"rule:{rule}"] += 1
            samples.append((number, name, alias, rule))

        ch["aliases"] = aliases
        if has_derived and has_curated:
            refs["aliasSource"] = SOURCE_MIXED
        elif has_derived:
            refs["aliasSource"] = SOURCE_DERIVED
        elif has_curated:
            refs["aliasSource"] = SOURCE_CURATED
        if alias_refs:
            refs["aliasRefs"] = alias_refs

    stats["before_aliases"] = before_aliases
    stats["after_aliases"] = sum(len(ch.get("aliases") or []) for ch in channels)
    stats["channels_with_aliases"] = sum(1 for ch in channels if ch.get("aliases"))
    for source in (SOURCE_DERIVED, SOURCE_CURATED, SOURCE_MIXED):
        stats[f"channels:{source}"] = sum(
            1 for ch in channels if (ch.get("refs") or {}).get("aliasSource") == source
        )
    return stats, conflicts, samples


def report(channels: list[dict], stats: Counter, conflicts, samples, sample_n: int) -> None:
    print(f"频道总数 {len(channels)}")
    print(f"别名总数 {stats['before_aliases']} -> {stats['after_aliases']}，"
          f"有别名频道 {stats['channels_with_aliases']}")
    print(f"来源分布：derived {stats['channels:derived']}，"
          f"curated {stats['channels:curated']}，mixed {stats['channels:mixed']}")
    print(f"派生新增 {stats['derived_added']}，已存在 {stats['derived_existing']}；"
          f"网络新增 {stats['curated_added']}，已存在 {stats['curated_existing']}，"
          f"冗余跳过 {stats['curated_redundant']}，冲突跳过 {stats['curated_conflict']}")
    rule_counts: Counter = Counter()
    for ch in channels:
        current = ch.get("aliases") or []
        for alias, rule in derived_candidates(ch):
            if alias in current:
                rule_counts[rule] += 1
    print("派生规则：" + "，".join(
        f"{rule} {count}" for rule, count in sorted(rule_counts.items())
    ))
    if conflicts:
        print(f"\n冲突 {len(conflicts)} 条（已跳过）：")
        for number, name, alias, rule, owners in conflicts[:20]:
            print(f"  {number} {name} -> {alias} [{rule}] 与 {owners} 冲突")
    if sample_n:
        print(f"\n派生别名抽样 {min(sample_n, len(samples))}/{len(samples)}：")
        rng = random.Random(20261201)
        for number, name, alias, rule in rng.sample(samples, min(sample_n, len(samples))):
            print(f"  {number} {name} -> {alias} [{rule}]")


def check(payload: dict, curated, sample_n: int) -> int:
    """校验 channels.json 与生成器当前输出一致，并检查来源字段自洽。"""
    channels = payload["channels"]
    probe = json.loads(json.dumps(payload, ensure_ascii=False))
    probe_stats, _, _ = build(probe["channels"], curated)
    errors: list[str] = []

    if json.dumps(probe, ensure_ascii=False, sort_keys=True) != json.dumps(
        payload, ensure_ascii=False, sort_keys=True
    ):
        errors.append("channels.json 与生成器输出不一致，请运行 scripts/gen_aliases.py --write")

    for ch in channels:
        refs = ch.get("refs") or {}
        source = refs.get("aliasSource")
        aliases = ch.get("aliases") or []
        number = ch.get("number", "?")
        if source and source not in (SOURCE_DERIVED, SOURCE_CURATED, SOURCE_MIXED):
            errors.append(f"{number}: aliasSource 非法 {source!r}")
        if aliases and not source:
            errors.append(f"{number}: 有别名但缺 aliasSource")
        if not aliases and source:
            errors.append(f"{number}: 无别名却有 aliasSource")
        if source == SOURCE_DERIVED and refs.get("aliasRefs"):
            errors.append(f"{number}: derived 频道不应有 aliasRefs")
        refs_map = refs.get("aliasRefs") or {}
        for alias in refs_map:
            if alias not in aliases:
                errors.append(f"{number}: aliasRefs 中的 {alias!r} 不在 aliases 里")
        if len(set(aliases)) != len(aliases):
            errors.append(f"{number}: aliases 内部重复")

    if errors:
        print(f"校验失败：{len(errors)} 个问题")
        for item in errors[:50]:
            print("  " + item)
        return 1
    print(f"校验通过：{len(channels)} 条频道，{probe_stats['after_aliases']} 个别名，来源标记自洽")
    return 0


def main() -> int:
    # 控制台编码兜底：GBK 等窄编码下打印冲突行里的「•」会抛 UnicodeEncodeError，
    # 而 report() 在写盘之前 —— 打印失败就等于 --write 没跑成。
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="生成频道别名（derived）+ 合并网络/人工别名（curated）")
    parser.add_argument("--write", action="store_true", help="写回 data/channels/channels.json")
    parser.add_argument("--check", action="store_true", help="校验 channels.json 是否为生成器最新输出")
    parser.add_argument("--report", action="store_true", help="只输出统计（默认行为）")
    parser.add_argument("--sample", type=int, default=0, help="额外打印 N 条派生别名供人工抽检")
    args = parser.parse_args()

    payload = load_payload()
    channels = payload["channels"]
    curated = load_curated()

    if args.check:
        return check(payload, curated, args.sample)

    before = json.dumps(channels, ensure_ascii=False, sort_keys=True)
    stats, conflicts, samples = build(channels, curated)

    report(channels, stats, conflicts, samples, args.sample)

    if args.write:
        if json.dumps(channels, ensure_ascii=False, sort_keys=True) == before:
            print("channels.json 无需更新")
        else:
            CHANNELS.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            print(f"已写入 {CHANNELS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
