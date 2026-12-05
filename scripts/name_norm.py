#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""频道名归一化：把各种写法折叠成同一 key，供别名派生与去重使用。

原先实现在 scripts/match.py（EPG 名称匹配），2026-12-04 随 EPG 模块移除后，
唯一仍在使用它的是 scripts/gen_aliases.py；为了让「派生别名去重」与历史规则保持一致，
这段逻辑原样保留在本模块，不重写：

    NFKC 折叠 → 繁转简（OpenCC，可选依赖） → 去括号内容 → 去「8m1080 / 1080P」等规格后缀
    → 去空格 / 连字符 / 间隔号 → 去「超高清 / 高清 / 频道 / 综合 / 电信」等噪声
    → CCTV-0x 前导零归一、CCTV-5+ 归一、中央台旧称归一

4K / 8K 只在**不是** CCTV-4K / CCTV-8K 品牌号时才删除（这两个是独立频道）。
"""
from __future__ import annotations

import re
import unicodedata

# 质量/来源噪声：这些词不参与频道身份判断。
# 4K/8K 不在这里全局删除：CCTV-4K / CCTV-8K 是独立频道，需保留品牌号。
DROP = (
    "超高清", "uhd", "高清", "hd", "频道", "综合", "电视台",
    "高码", "标清", "普清", "超清", "ipv6", "itv", "pdtv",
    "咪咕", "北联", "东联", "斯特", "电信", "联通", "移动",
)
DOTS = "·•﹒．・"
BRACKETED = re.compile(r"\(.*?\)|（.*?）|\[.*?\]|【.*?】|「.*?」")
SOURCE_PREFIX = re.compile(r"^备用源\d*\s*[:：]")
CCTV_NUMBER_ZERO = re.compile(r"(?i)(CCTV|CETV)[-\s_]*0+(\d+)")
CCTV5_PLUS = re.compile(r"(?i)\bCCTV[-\s_]*0?5\s*[Pp]\b")
MEGABIT_SUFFIX = re.compile(r"\d+[mM]\d+")
RESOLUTION_SUFFIX = re.compile(r"\d{3,4}[pPiI]")

try:  # 可选依赖：繁转简；缺失时退化为原文
    from opencc import OpenCC

    _T2S = OpenCC("t2s")
except Exception:  # pragma: no cover - 环境未安装时
    _T2S = None


def fold(text: str) -> str:
    """NFKC + 繁转简 + 去括号/符号，保留频道名主体。"""
    text = unicodedata.normalize("NFKC", text)
    if _T2S is not None:
        text = _T2S.convert(text)
    text = BRACKETED.sub("", text)
    # 先在带空格的原串上删「8m1080 / 1080P」，避免先去空格后把频道号一起吃掉。
    text = MEGABIT_SUFFIX.sub("", text)
    text = RESOLUTION_SUFFIX.sub("", text)
    for dot in DOTS:
        text = text.replace(dot, "")
    return re.sub(r"[\s\-–—_]+", "", text).lower()


def normalize(text: str) -> str:
    """归一化频道名：用于名称/别名索引与去重。"""
    text = fold(text)
    text = SOURCE_PREFIX.sub("", text)
    # 「中央电视台（综合）频道」是 CCTV-1 的旧称/全称，先于通用词删除处理。
    text = re.sub(r"中央(?:电视台)?(?:综合)?频道", "cctv1", text)
    text = re.sub(r"中国教育电视台?0?(\d)", r"cetv\1", text)
    text = text.replace("plus", "+").replace("＋", "+")
    text = CCTV_NUMBER_ZERO.sub(r"\1\2", text)
    text = CCTV5_PLUS.sub("cctv5+", text)
    # 4K/8K 作为频道品牌的一部分（CCTV-4K / CCTV-8K）时保留，其余按画质词删除。
    text = re.sub(r"(?<!cctv)4k", "", text)
    text = re.sub(r"(?<!cctv)8k", "", text)
    for token in DROP:
        text = text.replace(token, "")
    return text
