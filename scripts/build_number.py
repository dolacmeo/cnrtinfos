#!/usr/bin/env python3
"""台号生成 demo：把（区划、层级、类型、编号）拼成 10 位台号，并校验合法性。

号段（docs/id-spec.md §一.6）：
    中央 000000 / 大陆 1-6 / 港澳台 710000·810000·820000：10 位，编号 3 位。

用法：
    python scripts/build_number.py --gb 130000 --type tv --seq 1
    python scripts/build_number.py --demo
"""
import argparse
import re
import sys

PROVINCE = {
    "11": "北京", "12": "天津", "13": "河北", "14": "山西", "15": "内蒙古",
    "21": "辽宁", "22": "吉林", "23": "黑龙江", "31": "上海", "32": "江苏",
    "33": "浙江", "34": "安徽", "35": "福建", "36": "江西", "37": "山东",
    "41": "河南", "42": "湖北", "43": "湖南", "44": "广东", "45": "广西",
    "46": "海南", "50": "重庆", "51": "四川", "52": "贵州", "53": "云南",
    "54": "西藏", "61": "陕西", "62": "甘肃", "63": "青海", "64": "宁夏",
    "65": "新疆", "00": "中央", "71": "台湾", "81": "香港", "82": "澳门",
}

# 港澳台：10 位、编号 3 位、不设 800 / 900 段（§一.4）
HMT_REGIONS = ("710000", "810000", "820000")


def level_of(gb: str) -> str:
    if gb == "000000":
        return "central"
    if gb[2:] == "0000":
        return "province"
    if gb[4:] == "00":
        return "city"
    return "county"


def build(gb: str, media: str, seq: int, category: str = "normal") -> str:
    if not re.fullmatch(r"\d{6}", gb):
        raise ValueError(f"区划码必须是 6 位数字: {gb!r}")
    typ = "0" if media == "tv" else "1"
    if gb in HMT_REGIONS:
        # 港澳台：10 位、编号 3 位、不设 800 / 900 段（§一.4.4），容量 999（§一.4.5）
        if category != "normal":
            raise ValueError(f"港澳台号段不设 800 / 900 段，category 只能是 normal: {category!r}")
        if not 1 <= seq <= 999:
            raise ValueError("港澳台编号必须在 001-999")
        return f"{gb}{typ}{seq:03d}"
    if category == "iptv":
        # 境内 IPTV 与专有频道名录（refs.iptv）：三位编号 001-999 全部可用，不分普通 / 购物 / 付费段
        # （docs/decisions.md §11，2026-12-24 维护者决定）
        if not 1 <= seq <= 999:
            raise ValueError("IPTV 名录频道编号必须在 001-999")
        return f"{gb}{typ}{seq:03d}"
    if category == "shopping":
        if not 800 <= seq <= 899:
            raise ValueError("购物频道编号必须在 800-899")
    elif category == "paid":
        if not 900 <= seq <= 999:
            raise ValueError("付费频道编号必须在 900-999")
    else:
        if not 1 <= seq <= 799:
            raise ValueError("普通频道编号必须在 001-799")
    return f"{gb}{typ}{seq:03d}"


def region_label(gb: str) -> str:
    return f"{PROVINCE.get(gb[:2], '?')}/{level_of(gb)}"


def describe(number: str) -> str:
    gb, typ, seq = number[:6], number[6], number[7:]
    return (f"区划 {gb}（{region_label(gb)}） "
            f"类型 {typ}（{'电视' if typ == '0' else '广播'}） 编号 {seq}")


def demo() -> int:
    cases = [
        ("000000", "tv", 1, "normal", "CCTV-1 综合"),
        ("000000", "radio", 1, "normal", "中国之声"),
        ("130000", "tv", 1, "normal", "河北卫视"),
        ("130100", "tv", 1, "normal", "石家庄新闻综合频道"),
        ("310000", "tv", 800, "shopping", "上海东方购物频道"),
        ("430000", "tv", 900, "paid", "快乐垂钓"),
        ("419001", "tv", 1, "normal", "济源新闻综合频道"),
        # 境内 IPTV 名录：三位编号全部可用（不分 800 / 900 段）
        ("000000", "tv", 38, "iptv", "iHOT爱电竞（IPTV 名录）"),
        ("000000", "tv", 977, "iptv", "NewTV动作电影（IPTV 名录）"),
        # 港澳台：10 位、编号 3 位、不设 800 / 900 段
        ("810000", "tv", 1, "normal", "翡翠台（香港）"),
        ("810000", "tv", 801, "normal", "香港购物频道（无 800 段）"),
        ("710000", "tv", 1, "normal", "台视主频（台湾）"),
    ]
    for gb, media, seq, cat, name in cases:
        num = build(gb, media, seq, cat)
        print(f"{name:<24} {num}  {describe(num)}")
    # 反例
    for gb, media, seq, cat, why in [
        ("1300", "tv", 1, "normal", "区划码不足 6 位"),
        ("130000", "tv", 900, "normal", "普通段不能用到 900"),
        ("130000", "tv", 700, "shopping", "购物段必须 800-899"),
        ("810000", "tv", 1000, "normal", "港澳台编号 3 位，上限 999"),
        ("810000", "tv", 801, "shopping", "港澳台不设 800 购物段"),
        ("130000", "tv", 1000, "iptv", "IPTV 名录编号上限 999"),
    ]:
        try:
            build(gb, media, seq, cat)
            print(f"UNEXPECTED ok: {gb} {media} {seq} {cat}")
        except ValueError as e:
            print(f"rejected: {why} -> {e}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gb", help="6 位 GB/T 2260 区划码")
    ap.add_argument("--type", dest="media", choices=["tv", "radio"], default="tv")
    ap.add_argument("--seq", type=int, help="编号 001-999")
    ap.add_argument("--category", choices=["normal", "shopping", "paid", "iptv"], default="normal")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo or not args.gb:
        return demo()
    num = build(args.gb, args.media, args.seq, args.category)
    print(num)
    print(describe(num), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
