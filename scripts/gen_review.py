#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成审核台：单页外壳 + 按类目懒加载的数据文件。

产物：
    tools/review.html                单页外壳（模板 scripts/review_template.html）
    tools/review-data/manifest.js    类目索引 / 每类计数 / 全局进度 / 状态基线
    tools/review-data/<kind>.js      每个类目的条目，页面打开该类目时才加载

类目覆盖仓库全部数据线：频道、别名、频率、播出机构、台标与图片、设备机型与品牌、
网站目录、政策法规、总局名录快照、候选池、发布产物与文档。

只读遍历仓库，不改业务数据。用法：
    python scripts/gen_review.py            # 生成页面与数据文件
    python scripts/gen_review.py --check    # 只校验（不写文件），CI 用

状态：data/review/state.json，键为 kind:id；人工四标签 + 机检一态
    approved 已审核（仅人工）/ auto 机检通过（非人工）/ todo 待补充 / replace 需更换 /
    doubt 存疑 / 空 未审核
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
import urllib.parse
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_HTML = ROOT / "tools" / "review.html"
OUT_DATA = ROOT / "tools" / "review-data"
TEMPLATE = ROOT / "scripts" / "review_template.html"
STATE = ROOT / "data" / "review" / "state.json"
MANIFEST = ROOT / "data" / "verified" / "manifest.tsv"

IMG = ROOT / "images"
PREFIX = "../"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
SCHEMA = "cnrtinfos/review/4"

LEVEL_CN = {"central": "央级", "province": "省级", "city": "市级", "county": "县级"}
CATEGORY_CN = {
    "general": "综合", "news": "新闻", "sports": "体育", "movie": "影视", "kids": "少儿",
    "education": "教育", "business": "财经", "science": "科普", "culture": "文化",
    "agriculture": "农业", "shopping": "购物", "paid": "付费", "other": "其他",
    "traffic": "交通", "music": "音乐", "life": "生活", "elder": "老年", "ethnic": "民族",
}
TYPE_CN = {"iptv": "IPTV", "ott": "OTT", "cable": "有线", "converter": "转换器"}

# 详情页可修订的字段：from 指向条目现有值（cell:序号 / src / meta）。
# 只有这里列出的字段会被保存与落地，避免自由键值写进业务数据。
EDIT_FIELDS = {
    "channel": [
        {"key": "name", "label": "名称", "type": "text"},
        {"key": "mediaType", "label": "类型", "type": "select", "options": ["电视", "广播"]},
        {"key": "level", "label": "层级", "type": "select", "options": ["央级", "省级", "市级", "县级"]},
        {"key": "category", "label": "分类", "type": "select",
         "options": ["综合", "新闻", "体育", "影视", "少儿", "教育", "财经", "科普", "文化",
                     "农业", "购物", "付费", "其他", "交通", "音乐", "生活", "老年", "民族"]},
        {"key": "province", "label": "省 / 区划", "type": "text"},
        {"key": "license", "label": "许可证号", "type": "text"},
        {"key": "status", "label": "状态", "type": "select", "options": ["active", "legacy"]},
        {"key": "logoSource", "label": "台标来源 URL", "type": "text"},
    ],
    "alias": [
        {"key": "alias", "label": "别名", "type": "text"},
        {"key": "source", "label": "来源 URL", "type": "text"},
        {"key": "note", "label": "备注", "type": "text"},
    ],
    "freq": [
        {"key": "band", "label": "波段", "type": "select", "options": ["FM", "AM", "MW"]},
        {"key": "value", "label": "频率值", "type": "text"},
        {"key": "unit", "label": "单位", "type": "select", "options": ["MHz", "kHz"]},
        {"key": "city", "label": "城市", "type": "text"},
        {"key": "sourceTier", "label": "来源层级", "type": "select", "options": ["1", "2", "3"]},
        {"key": "updatedAt", "label": "来源日期", "type": "text"},
        {"key": "source", "label": "来源 URL", "type": "text"},
        {"key": "note", "label": "备注", "type": "text"},
    ],
    "img": [
        {"key": "source", "label": "来源 URL", "type": "text"},
    ],
    "alt": [
        {"key": "source", "label": "候选来源 URL", "type": "text"},
        {"key": "reason", "label": "理由", "type": "text"},
    ],
    "model": [
        {"key": "brandName", "label": "品牌", "type": "text"},
        {"key": "model", "label": "型号", "type": "text"},
        {"key": "type", "label": "类型", "type": "select", "options": ["IPTV", "OTT", "有线", "转换器"]},
        {"key": "carriers", "label": "运营商（逗号分隔）", "type": "text"},
        {"key": "releaseDate", "label": "上市", "type": "text"},
        {"key": "productionPeriod", "label": "量产周期", "type": "text"},
        {"key": "os", "label": "系统", "type": "text"},
        {"key": "osVersion", "label": "系统版本", "type": "text"},
        {"key": "cpu", "label": "CPU", "type": "text"},
        {"key": "cpuCores", "label": "CPU 核心", "type": "text"},
        {"key": "gpu", "label": "GPU", "type": "text"},
        {"key": "ram", "label": "RAM", "type": "text"},
        {"key": "rom", "label": "ROM", "type": "text"},
        {"key": "wifi", "label": "WiFi", "type": "text"},
        {"key": "ethernet", "label": "以太网", "type": "text"},
        {"key": "evidenceLevel", "label": "证据等级", "type": "select", "options": ["A", "B", "C"]},
        {"key": "confidence", "label": "置信度", "type": "select", "options": ["high", "medium", "low"]},
        {"key": "dataCompleteness", "label": "完整度", "type": "text"},
        {"key": "notes", "label": "备注", "type": "text"},
    ],
    "brand": [
        {"key": "name", "label": "名称", "type": "text"},
        {"key": "nameEn", "label": "英文名", "type": "text"},
        {"key": "fullName", "label": "全称", "type": "text"},
        {"key": "type", "label": "类型", "type": "select", "options": ["vendor", "carrier", "other"]},
        {"key": "carrier", "label": "运营商", "type": "text"},
        {"key": "website", "label": "官网", "type": "text"},
        {"key": "logo", "label": "LOGO 路径", "type": "text"},
    ],
    "site": [
        {"key": "name", "label": "名称", "type": "text"},
        {"key": "domain", "label": "域名", "type": "text"},
        {"key": "url", "label": "网址", "type": "text"},
        {"key": "company", "label": "公司", "type": "text"},
        {"key": "types", "label": "类型（斜杠分隔）", "type": "text"},
        {"key": "description", "label": "简介", "type": "text"},
        {"key": "ownership", "label": "所有制", "type": "select", "options": ["state", "private", "mixed", "foreign"]},
        {"key": "license", "label": "网络视听许可证号", "type": "text"},
        {"key": "logoSource", "label": "图标来源 URL", "type": "text"},
    ],
}

# 只审核这些类目；其余（机构表 / 法规 / 快照 / 候选池 / 发布 / 文档）是参考数据，不进审核台。
REVIEW_KINDS = ["channel", "alias", "freq", "img", "alt", "model", "brand", "site"]

# 候选池类目的判定：单选，提交后进 state.json 的 choice 字段，由应用脚本落成 decisions。
CHOICES = {
    "cand_alias": ["采纳", "不采纳", "待查"],
    "cand_alias_review": ["采纳", "不采纳", "待查"],
    "cand_hmt": ["收录", "不收录", "待查"],
    "cand_local": ["收录", "不收录", "待查"],
    "cand_freq": ["补日期", "替换来源", "保留"],
    "cand_logo_gap": ["采用", "不采用", "待查"],
    "cand_logo_src": ["采用", "不采用", "待查"],
    "cand_changes": ["转正", "存疑", "不采用"],
    "cand_model_gaps": ["已补", "待补", "不补"],
    "cand_vendor_audit": ["可用", "重做", "不用"],
}

_HASH_CACHE = {}


def sha256_file(path: Path) -> str:
    key = (str(path), path.stat().st_size, path.stat().st_mtime_ns)
    hit = _HASH_CACHE.get(key)
    if hit:
        return hit
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    digest = h.hexdigest()
    _HASH_CACHE[key] = digest
    return digest


def png_size(path: Path):
    with path.open("rb") as fh:
        head = fh.read(33)
    if len(head) < 24 or head[:8] != PNG_MAGIC:
        return None
    return struct.unpack(">II", head[16:24])


def image_size(path: Path):
    if path.suffix.lower() == ".png":
        size = png_size(path)
        if size:
            return size
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def has_alpha(path: Path) -> bool:
    try:
        from PIL import Image
        with Image.open(path) as im:
            return "A" in im.getbands() or "transparency" in im.info
    except Exception:
        return False


def domain_of(url: str) -> str:
    try:
        parts = urllib.parse.urlsplit(url)
        return parts.netloc
    except ValueError:
        return ""


def read_tsv(path: Path):
    """读 TSV：注释行里带 >=2 个制表符的第一行当作表头（本仓库惯例），其余注释跳过。"""
    if not path.exists():
        return [], []
    header = None
    rows = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.lstrip().startswith("#"):
            if header is None and line.count("\t") >= 2:
                header = [h.strip() for h in line.lstrip("# ").split("\t")]
            continue
        if header is None:
            header = [h.strip() for h in line.split("\t")]
            continue
        rows.append(line.split("\t"))
    return header or [], rows


STATE_ERROR = ""


def load_state():
    global STATE_ERROR
    STATE_ERROR = ""
    if not STATE.exists():
        return {}, "none"
    raw = STATE.read_bytes()
    try:
        doc = json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError as exc:
        STATE_ERROR = "state.json 解析失败: " + str(exc)
        return {}, hashlib.sha256(raw).hexdigest()[:8]
    return doc.get("items") or {}, hashlib.sha256(raw).hexdigest()[:8]


def load_manifest():
    locked = {}
    if not MANIFEST.exists():
        return locked
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 2:
            locked[parts[0].strip()] = parts[1].strip()
    return locked


def human_bytes(n: int) -> str:
    if n >= 1 << 20:
        return "%.1f MB" % (n / (1 << 20))
    if n >= 1 << 10:
        return "%d KB" % round(n / (1 << 10))
    return "%d B" % n


def mtime_str(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d")


def dedupe(ident: str, used: set) -> str:
    if ident not in used:
        used.add(ident)
        return ident
    n = 2
    while (ident + "~" + str(n)) in used:
        n += 1
    out = ident + "~" + str(n)
    used.add(out)
    return out


def mk(ident, label, cells, issues=None, meta="", thumb="", url="", lock="", src="", sub="", alts=None, default_state="", fields=None):
    item = {"id": str(ident), "label": str(label), "cells": [str(c) for c in cells]}
    problems = [str(x) for x in (issues or []) if x]
    if problems:
        item["issues"] = problems
    for key, value in (("meta", meta), ("thumb", thumb), ("url", url), ("lock", lock), ("src", src), ("sub", sub)):
        if value:
            item[key] = value
    if alts:
        item["alts"] = alts
    if default_state:
        item["state"] = default_state
    if fields:
        item["fields"] = {str(k): str(v if v is not None else "") for k, v in fields.items()}
    return item


def kind_obj(key, domain, label, desc, id_label, columns, items):
    return {
        "key": key, "domain": domain, "label": label, "desc": desc,
        "idLabel": id_label, "columns": list(columns), "items": items,
    }


def counts_of(items):
    c = {"approved": 0, "auto": 0, "todo": 0, "replace": 0, "doubt": 0, "idle": 0}
    for it in items:
        st = it.get("state") or ""
        if st in c:
            c[st] += 1
        else:
            c["idle"] += 1
    return c


def attach_state(state, kinds):
    for k in kinds:
        for it in k["items"]:
            saved = state.get(k["key"] + ":" + it["id"]) or {}
            if saved:
                it["state"] = saved.get("state") or ""
            if saved.get("note"):
                it["note"] = saved["note"]
            if saved.get("pick"):
                it["pick"] = saved["pick"]


def build():
    required = [
        ROOT / "data" / "channels" / "channels.json",
        ROOT / "data" / "channels" / "broadcasters.json",
        ROOT / "data" / "devices" / "models.json",
        ROOT / "data" / "devices" / "brands.json",
        ROOT / "data" / "websites" / "websites.json",
        ROOT / "data" / "regulations" / "index.json",
        ROOT / "scripts" / "review_template.html",
    ]
    missing = [p.relative_to(ROOT).as_posix() for p in required if not p.is_file()]
    if missing:
        raise SystemExit("缺少数据文件: " + ", ".join(missing))
    locked = load_manifest()
    state, base = load_state()
    channels = json.loads((ROOT / "data" / "channels" / "channels.json").read_text(encoding="utf-8"))["channels"]
    by_number = {c["number"]: c for c in channels}
    logo_files = {p.stem: p for p in sorted((IMG / "channels" / "raw").glob("*.png"))}
    logo_files.update({p.stem: p for p in sorted((IMG / "channels" / "raw").glob("*.svg"))})

    def lock_of(rel: str, digest=None) -> str:
        if rel not in locked:
            return ""
        target = ROOT / rel
        if not target.is_file():
            return "missing"
        return "locked" if (digest or sha256_file(target)) == locked[rel] else "changed"

    kinds = []

    # ---------- 频道 ----------
    ch_items = []
    for c in channels:
        num = c["number"]
        has_logo = num in logo_files
        refs = c.get("refs") or {}
        src = refs.get("logoSource") or ""
        issues = []
        if not c.get("aliases"):
            issues.append("无别名")
        if not has_logo:
            issues.append("无台标")
        freqs = c.get("frequencies") or []
        if c.get("mediaType") == "radio" and not freqs:
            issues.append("无频率")
        if has_logo and not src:
            issues.append("台标缺来源")
        cells = [
            num, c.get("name") or "",
            "电视" if c.get("mediaType") == "tv" else "广播",
            LEVEL_CN.get(c.get("level") or "", c.get("level") or ""),
            (c.get("region") or {}).get("province") or "",
            CATEGORY_CN.get(c.get("category") or "", c.get("category") or ""),
            str(len(c.get("aliases") or [])),
            str(len(freqs)),
            "有" if has_logo else "缺",
        ]
        meta = "id " + (c.get("id") or "") + " · 总局 " + (refs.get("nrta") or "—")
        thumb = PREFIX + "images/channels/raw/" + num + ".png" if has_logo else ""
        fields = {
            "name": c.get("name") or "",
            "mediaType": "电视" if c.get("mediaType") == "tv" else "广播",
            "level": LEVEL_CN.get(c.get("level") or "", c.get("level") or ""),
            "category": CATEGORY_CN.get(c.get("category") or "", c.get("category") or ""),
            "province": (c.get("region") or {}).get("province") or "",
            "license": str(c.get("license") or ""),
            "status": c.get("status") or "",
            "logoSource": refs.get("logoSource") or "",
        }
        ch_items.append(mk(num, c.get("name") or num, cells, issues, meta=meta, thumb=thumb, fields=fields))
    kinds.append(kind_obj("channel", "ch", "频道记录", "data/channels/channels.json 全部频道记录（名称、层级、分类、别名与频率数量）", "台号",
                          ["台号", "名称", "类型", "层级", "省", "分类", "别名", "频率", "台标"], ch_items))

    # ---------- 人工别名 ----------
    alias_items = []
    header, rows = read_tsv(ROOT / "data" / "channels" / "aliases.curated.tsv")
    for row in rows:
        d = dict(zip(header, row))
        num = d.get("number", "")
        alias = d.get("alias", "")
        ch = by_number.get(num) or {}
        cells = [num, ch.get("name") or "", alias, domain_of(d.get("source", "")) or "—", d.get("note", "")]
        alias_items.append(mk(num + "|" + alias, (ch.get("name") or num) + " · " + alias, cells,
                              url=d.get("source", ""), meta="人工别名",
                              fields={"alias": alias, "source": d.get("source", ""), "note": d.get("note", "")}))
    kinds.append(kind_obj("alias", "ch", "人工别名", "aliases.curated.tsv：逐条带来源 URL 的人工录入别名", "台号 | 别名",
                          ["台号", "频道", "别名", "来源域名", "备注"], alias_items))

    # ---------- 广播频率 ----------
    freq_items = []
    freq_used = set()
    header, rows = read_tsv(ROOT / "data" / "channels" / "frequencies.tsv")
    for row in rows:
        d = dict(zip(header, row))
        num = d.get("number", "")
        ch = by_number.get(num) or {}
        tier = d.get("sourceTier", "")
        updated = d.get("updatedAt", "")
        src = d.get("source", "")
        issues = []
        if not tier:
            issues.append("缺来源层级")
        elif tier not in ("1", "2"):
            issues.append("层级 " + tier + "（弱来源）")
        if not updated:
            issues.append("缺来源日期")
        if not src:
            issues.append("缺来源 URL")
        cells = [num, ch.get("name") or "", d.get("band", ""), d.get("value", "") + d.get("unit", ""),
                 d.get("city", ""), tier or "—", updated or "—", domain_of(src) or "—"]
        label = (ch.get("name") or num) + " " + d.get("band", "") + " " + d.get("value", "") + d.get("unit", "")
        fid = dedupe(num + "|" + d.get("band", "") + "|" + d.get("value", "") + "|" + d.get("city", ""), freq_used)
        freq_items.append(mk(fid, label, cells, issues, src=src, url=src, meta=d.get("note", ""),
                             fields={"band": d.get("band", ""), "value": d.get("value", ""),
                                     "unit": d.get("unit", ""), "city": d.get("city", ""),
                                     "sourceTier": d.get("sourceTier", ""), "updatedAt": d.get("updatedAt", ""),
                                     "source": d.get("source", ""), "note": d.get("note", "")}))
    kinds.append(kind_obj("freq", "ch", "广播频率", "frequencies.tsv：每个频道每条频率一行，来源与层级逐条可查", "台号 | 波段 | 频率",
                          ["台号", "频道", "波段", "频率", "城市", "层级", "更新", "来源域名"], freq_items))

    # 有来源 URL 的条目做机检过审，但不再计入人工「已审核」。
    # 层级 3（百科、商业站点、台标图面）仍需按 L4-02 等更优来源替换。
    for it in freq_items:
        fld = it.get("fields") or {}
        _tier = (fld.get("sourceTier") or "").strip()
        _src = (fld.get("source") or "").strip()
        _note = fld.get("note") or ""
        if not _src:
            continue
        if _tier in ("1", "2"):
            it["state"] = "auto"
            it["note"] = "机检通过（非人工）：官方来源（层级 %s）" % _tier
        elif _tier == "3" and "台标" in _note:
            it["state"] = "auto"
            it["note"] = "机检通过（非人工）：台标图面（频道标志）"
        elif _tier == "3":
            it["state"] = "auto"
            it["note"] = "机检通过（非人工）：百科 / 商业站点（层级 3）"
        else:
            it["state"] = "auto"
            it["note"] = "机检通过（非人工）：有来源 URL（未标层级）"

    # ---------- 频率官方来源清单 ----------
    fsrc_items = []
    fsrc_used = set()
    header, rows = read_tsv(ROOT / "data" / "channels" / "frequency-sources.tsv")
    for row in rows:
        d = dict(zip(header, row))
        issues = []
        if d.get("status") == "dead":
            issues.append("页面已失效")
        elif d.get("status") == "notfound":
            issues.append("未找到官方页")
        if d.get("freqContent") in ("no", "notfound"):
            issues.append("页面无频率")
        cells = [d.get("province", ""), d.get("kind", ""), d.get("status", ""), d.get("freqContent", ""),
                 d.get("lastChecked", ""), d.get("note", "")]
        sid = d.get("source_id") or (d.get("kind", "station") + "|" + d.get("province", ""))
        fsrc_items.append(mk(dedupe(sid, fsrc_used), d.get("name", ""), cells, issues,
                             url=d.get("url", ""), src=d.get("url", "")))
    kinds.append(kind_obj("freqsrc", "ch", "频率来源清单", "frequency-sources.tsv：频率数据的官方发布位置与实测状态", "source_id",
                          ["省", "类型", "状态", "频率内容", "实测日", "备注"], fsrc_items))

    # ---------- 播出机构 ----------
    bc_doc = json.loads((ROOT / "data" / "channels" / "broadcasters.json").read_text(encoding="utf-8"))
    bc_items = []
    for e in bc_doc.get("prefecture") or []:
        issues = []
        if not e.get("License"):
            issues.append("无持证号")
        cells = ["地级以上", e.get("Province", ""), e.get("Name", ""), e.get("License", "") or "—",
                 str(e.get("TvCount", "")), str(e.get("RadioCount", ""))]
        bc_items.append(mk(e.get("License") or e.get("Name", ""), e.get("Name", ""), cells, issues))
    for e in bc_doc.get("county") or []:
        cells = ["县级", e.get("Province", ""), e.get("Name", ""), e.get("License", "") or "—", "—", "—"]
        bc_items.append(mk(e.get("License") or e.get("Name", ""), e.get("Name", ""), cells))
    for e in bc_doc.get("mobile") or []:
        cells = ["移动数字电视", "—", e.get("Name", ""), e.get("CallSign", "") or "—", "—", "—"]
        bc_items.append(mk("mobile|" + (e.get("CallSign") or e.get("Name", "")), e.get("Name", ""), cells,
                           meta=e.get("Owner", "")))
    kinds.append(kind_obj("broadcaster", "ch", "播出机构", "broadcasters.json：地级以上 411 + 县级 + 移动数字电视，含持证号与频道数", "持证号 / 名称",
                          ["层级", "省", "名称", "许可证", "电视数", "广播数"], bc_items))

    # ---------- 图片（台标 / 运营商 / 供应商 / 候选） ----------
    img_items = []
    alts_map = {}
    ah, arows = read_tsv(IMG / "channels" / "doubt" / "meta.tsv")
    for row in arows:
        d = dict(zip(ah, row))
        num = d.get("number", "")
        site = d.get("site", "")
        rel_alt = "images/channels/doubt/%s--%s.png" % (num, site)
        if not site or not (ROOT / rel_alt).is_file():
            continue
        alts_map.setdefault(num, []).append({
            "key": site, "site": site,
            "thumb": PREFIX + rel_alt + "?v=" + sha256_file(ROOT / rel_alt)[:8],
            "url": PREFIX + rel_alt, "file": rel_alt,
            "label": "候选 · " + site,
            "cells": [d.get("oursSize", ""), d.get("altSize", ""), domain_of(d.get("sourceUrl", ""))],
            "source": d.get("sourceUrl", ""),
            "reason": d.get("reason", ""),
        })
    logo_hashes = {}
    digest_of = {}
    dup_of = {}
    for stem, path in logo_files.items():
        digest = sha256_file(path)
        digest_of[stem] = digest
        if digest in logo_hashes:
            dup_of[stem] = logo_hashes[digest]
            dup_of.setdefault(logo_hashes[digest], stem)
        else:
            logo_hashes[digest] = stem

    # 广播台标的视觉识别文字：用来排除图上印着 TV / 电视台 的非广播台标
    _radio_text = {}
    _vt = ROOT / "data" / "channels" / "candidates" / "radio-logo-vision.tsv"
    if _vt.exists():
        for _line in _vt.read_text(encoding="utf-8").splitlines():
            _p = _line.split("\t")
            if len(_p) >= 9 and _p[0].strip() and _p[0].strip() != "number":
                _radio_text[_p[0].strip()] = _p[8]

    def _size_ok(w, h):
        # 长边 ≥256、短边 ≥128 即视为够清晰
        return max(w, h) >= 256 and min(w, h) >= 128

    def _radio_text_ok(stem):
        txt = _radio_text.get(stem)
        if txt is None:
            return False
        low = txt.lower()
        # 只禁 TV 与「广播电视台」；出现 广播 / 电台 / 频率 / 频点 都是合格广播台标
        if ("tv" in low) or ("广播电视台" in txt):
            return False
        return True

    def channel_meta(ch):
        if not ch:
            return ""
        bits = ["电视" if ch.get("mediaType") == "tv" else "广播",
                LEVEL_CN.get(ch.get("level") or "", ch.get("level") or ""),
                (ch.get("region") or {}).get("province") or "",
                CATEGORY_CN.get(ch.get("category") or "", ch.get("category") or "")]
        if ch.get("license"):
            bits.append("执照 " + str(ch["license"]))
        bits.append("别名 %d" % len(ch.get("aliases") or []))
        if ch.get("frequencies"):
            bits.append("频率 %d" % len(ch["frequencies"]))
        return " · ".join([b for b in bits if b])

    for stem, path in logo_files.items():
        ch = by_number.get(stem) or {}
        size = png_size(path)
        w, h = size if size else (0, 0)
        rel = "images/channels/raw/" + path.name
        src = ((ch.get("refs") or {}).get("logoSource") or "")
        issues = []
        if size and w < 100:
            issues.append("宽度 %dpx < 100" % w)
        if not size:
            issues.append("不是 PNG")
        if stem in dup_of:
            issues.append("与 %s 重复" % dup_of[stem])
        if not src:
            issues.append("缺来源")
        _auto = ""
        _radio_ok = (ch.get("mediaType") != "radio") or _radio_text_ok(stem)
        if size and _size_ok(w, h) and has_alpha(path) and src and not alts_map.get(stem) and _radio_ok:
            _auto = "机检通过（非人工）：%d×%d 透明 PNG，来源 %s" % (w, h, domain_of(src) or "已标注")
        elif (ch.get("mediaType") == "radio" and size and _size_ok(w, h) and src
              and stem not in dup_of and _radio_ok):
            _auto = "机检通过（非人工）：广播台标 %d×%d，图上无 TV/电视台，来源 %s" % (w, h, domain_of(src) or "已标注")
        cells = ["%d×%d" % (w, h) if size else "—", human_bytes(path.stat().st_size),
                 (dup_of.get(stem) or "—"), domain_of(src) or "—"]
        item = mk(rel, ch.get("name") or stem, cells, issues,
                  thumb=PREFIX + rel + "?v=" + digest_of[stem][:8], url=PREFIX + rel,
                  lock=lock_of(rel, digest_of[stem]), src=src, meta=channel_meta(ch), sub="logo", default_state=("auto" if _auto else ""),
                  fields={"source": src})
        if _auto:
            item["note"] = _auto
        alts = alts_map.get(stem)
        _mt = "电视" if ch.get("mediaType") == "tv" else ("广播" if ch.get("mediaType") == "radio" else "")
        if _mt:
            item["mediaType"] = _mt
        if alts:
            item["alts"] = alts
            item["alt"] = alts[0]
            item["issues"] = item.get("issues", []) + ["有更大的候选图"]
        img_items.append(item)

    for c in channels:
        num = c["number"]
        if num in logo_files:
            continue
        rel = "images/channels/raw/" + num + ".png"
        img_items.append(mk(rel, c.get("name") or num, ["—", "—", "—", "—"],
                            ["缺图：raw 目录没有这个文件"], meta=channel_meta(c), sub="logo",
                            fields={"source": ""}))

    # 缺图站位不进「待办」，统一归「待补充」
    for _it in img_items:
        if _it.get("sub") == "logo" and not _it.get("thumb"):
            _it["state"] = "todo"
            _it["note"] = _it.get("note") or "缺图：待补充"
            _mc = by_number.get(_it["id"].rsplit("/", 1)[-1][:-4]) or {}
            _mmt = "电视" if _mc.get("mediaType") == "tv" else ("广播" if _mc.get("mediaType") == "radio" else "")
            if _mmt:
                _it["mediaType"] = _mmt
    carrier_names = {"cm": "中国移动", "ct": "中国电信", "cu": "中国联通", "cbn": "中国广电"}
    for path in sorted((IMG / "carriers").glob("*.png")):
        stem = path.stem
        code = stem.split("-")[0]
        variant = "暗色" if stem.endswith("-dark") else "浅色"
        rel = "images/carriers/" + path.name
        size = png_size(path)
        w, h = size if size else (0, 0)
        issues = [] if (w, h) == (1100, 300) else ["画幅不是 1100×300"]
        img_items.append(mk(rel, carrier_names.get(code, code) + " " + variant,
                            ["%d×%d" % (w, h) if size else "—", human_bytes(path.stat().st_size), "—", variant],
                            issues, thumb=PREFIX + rel, url=PREFIX + rel, lock=lock_of(rel),
                            meta="运营商 LOGO", sub="carrier", fields={"source": ""}))

    vendor_src = {}
    for row in read_tsv(ROOT / "data" / "devices" / "candidates" / "vendor-logo-audit.tsv")[1]:
        if len(row) >= 5 and row[4].strip().startswith("http"):
            vendor_src[row[0].strip()] = row[4].strip()
    for path in sorted((IMG / "vendors").glob("*.png")):
        rel = "images/vendors/" + path.name
        size = image_size(path)
        w, h = size if size else (0, 0)
        issues = [] if (size and w >= 256) else ["宽度 %dpx < 256" % w]
        img_items.append(mk(rel, path.stem, ["%d×%d" % (w, h) if size else "—", human_bytes(path.stat().st_size),
                                             "透明" if has_alpha(path) else "不透明", "—"], issues,
                            thumb=PREFIX + rel, url=PREFIX + rel, lock=lock_of(rel),
                            src=vendor_src.get(path.stem, ""), meta="供应商 LOGO", sub="vendor",
                            fields={"source": vendor_src.get(path.stem, "")}))

    models_doc = json.loads((ROOT / "data" / "devices" / "models.json").read_text(encoding="utf-8"))
    photo_owner = {}
    photo_src = {}
    for m in models_doc.get("models") or []:
        for im in (m.get("images") or []):
            p = im.get("path") or ""
            if p:
                photo_owner[p] = "%s %s" % (m.get("brandName") or "", m.get("model") or "")
                photo_src[p] = im.get("sourceUrl") or ""
    for path in sorted(list((IMG / "devices").glob("*.jpg")) + list((IMG / "devices").glob("*.png"))):
        rel = "images/devices/" + path.name
        size = image_size(path)
        w, h = size if size else (0, 0)
        owner = photo_owner.get(rel, "")
        issues = [] if owner else ["未被机型引用"]
        img_items.append(mk(rel, owner or path.stem, ["%d×%d" % (w, h) if size else "—",
                                                     human_bytes(path.stat().st_size), "—", owner or "—"], issues,
                            thumb=PREFIX + rel, url=PREFIX + rel, lock=lock_of(rel),
                            src=photo_src.get(rel, ""), meta="设备照片", sub="photo",
                            fields={"source": photo_src.get(rel, "")}))
    # 设备照片归「机型」类目复核，不混进台标审核
    img_items = [x for x in img_items if x.get("sub") not in ("photo", "carrier", "vendor")]
    kinds.append(kind_obj("img", "img", "台标", "台标 raw：缺图站位归待补充；运营商 / 供应商 / 设备照片不在这里", "台号（images/channels/raw）",
                          ["尺寸", "大小", "内容重复", "来源域名 / 类型"], img_items))

    # 图标一旦确定（img 条目已审核），该台号其余候选不再进入审核列表
    _settled = {
        key.split(":", 1)[1].rsplit("/", 1)[-1][:-4]
        for key, rec in state.items()
        if key.startswith("img:images/channels/raw/") and (rec or {}).get("state") == "approved"
    }
    alt_items = []
    for stem, alts in alts_map.items():
        if stem in _settled:
            continue
        ch = by_number.get(stem) or {}
        for a in alts:
            alt_items.append(mk(stem + "|" + a["site"], (ch.get("name") or stem) + " · 候选 " + a["site"],
                                [a["cells"][0], a["cells"][1], a["cells"][2], a["reason"]],
                                thumb=a["thumb"], url=a["url"], src=a["source"], meta="候选台标",
                                fields={"source": a["source"], "reason": a["reason"]}))
    kinds.append(kind_obj("alt", "img", "候选台标", "doubt/ + meta.tsv：存疑台标的备选图，采纳后覆盖 raw/", "台号 | 站点",
                          ["现有尺寸", "候选尺寸", "来源域名", "理由"], alt_items))
    for _it in alt_items:
        _ch = by_number.get(_it["id"].split("|")[0]) or {}
        _mt2 = "电视" if _ch.get("mediaType") == "tv" else ("广播" if _ch.get("mediaType") == "radio" else "")
        if _mt2:
            _it["mediaType"] = _mt2

    # ---------- 设备 ----------
    model_items = []
    for m in models_doc.get("models") or []:
        hw = m.get("hardware") or {}
        imgs = m.get("images") or []
        first = (imgs[0].get("path") or "") if imgs else ""
        issues = []
        if not imgs:
            issues.append("无产品图")
        elif first and not (ROOT / first).is_file():
            issues.append("产品图文件缺失")
        if not hw.get("cpu"):
            issues.append("无 CPU")
        if m.get("evidenceLevel") == "C":
            issues.append("证据 C")
        ram, rom = hw.get("ram"), hw.get("rom")
        mem = "/".join([x for x in (ram, rom) if x]) or "—"
        cells = [m.get("brandName", ""), m.get("model", ""), TYPE_CN.get(m.get("type"), m.get("type") or ""),
                 ",".join(m.get("carriers") or []) or "—", m.get("releaseDate") or "—", hw.get("cpu") or "—",
                 mem, "有" if imgs else "无", m.get("evidenceLevel") or "—", str(m.get("dataCompleteness") or "—")]
        sysd = m.get("system") or {}
        model_fields = {
            "brandName": m.get("brandName") or "", "model": m.get("model") or "",
            "type": TYPE_CN.get(m.get("type"), m.get("type") or ""),
            "carriers": ",".join(m.get("carriers") or []),
            "releaseDate": m.get("releaseDate") or "", "productionPeriod": m.get("productionPeriod") or "",
            "os": sysd.get("os") or "", "osVersion": sysd.get("version") or "",
            "cpu": hw.get("cpu") or "", "cpuCores": str(hw.get("cpuCores") or ""),
            "gpu": hw.get("gpu") or "", "ram": hw.get("ram") or "", "rom": hw.get("rom") or "",
            "wifi": hw.get("wifi") or "", "ethernet": hw.get("ethernet") or "",
            "evidenceLevel": m.get("evidenceLevel") or "", "confidence": m.get("confidence") or "",
            "dataCompleteness": str(m.get("dataCompleteness") or ""), "notes": m.get("notes") or "",
        }
        model_items.append(mk(m.get("id", ""), (m.get("brandName") or "") + " " + (m.get("model") or ""), cells, issues,
                              thumb=PREFIX + first if first else "", meta=m.get("notes", ""), fields=model_fields))
    kinds.append(kind_obj("model", "dev", "机型", "data/devices/models.json：品牌、型号、运营商、硬件规格与证据等级", "model id",
                          ["品牌", "型号", "类型", "运营商", "上市", "CPU", "RAM/ROM", "图", "证据", "完整度"], model_items))

    brands_doc = json.loads((ROOT / "data" / "devices" / "brands.json").read_text(encoding="utf-8"))
    brand_items = []
    for b in brands_doc.get("brands") or []:
        logo = b.get("logo") or ""
        path = ROOT / logo if logo else None
        size = image_size(path) if path and path.is_file() else None
        issues = []
        if logo and not (path and path.is_file()):
            issues.append("LOGO 文件缺失")
        if size and size[0] < 256:
            issues.append("LOGO 宽 %dpx < 256" % size[0])
        cells = [b.get("code", ""), b.get("name", ""), b.get("type", ""), b.get("carrier") or "—",
                 str(b.get("modelCount") or ""), (str(size[0]) + "px") if size else "缺"]
        brand_fields = {"name": b.get("name", ""), "nameEn": b.get("nameEn", ""),
                        "fullName": b.get("fullName", ""), "type": b.get("type", ""),
                        "carrier": b.get("carrier") or "", "website": b.get("website", ""), "logo": logo}
        brand_items.append(mk(b.get("code", ""), b.get("name", ""), cells, issues,
                              thumb=PREFIX + logo if logo else "", meta=b.get("fullName", ""), fields=brand_fields))
    kinds.append(kind_obj("brand", "dev", "品牌", "data/devices/brands.json：品牌、厂商全称、LOGO 与型号数", "品牌 code",
                          ["code", "名称", "类型", "运营商", "型号数", "LOGO"], brand_items))

    # ---------- 网站 ----------
    sites_doc = json.loads((ROOT / "data" / "websites" / "websites.json").read_text(encoding="utf-8"))
    site_items = []
    icon_rank_of = {}
    for s in sites_doc.get("sites") or []:
        lic = s.get("networkLicense") or {}
        logo = s.get("logo") or ""
        fmt = (s.get("logoFormat") or "").lower()
        if not fmt and logo:
            fmt = Path(logo).suffix.lstrip(".").lower()
        logo_path = (ROOT / logo) if logo else None
        alpha = fmt == "svg"
        if fmt == "png" and logo_path is not None and logo_path.is_file():
            alpha = has_alpha(logo_path)
        if fmt == "svg":
            icon_rank = 0
        elif fmt == "png" and alpha:
            icon_rank = 1
        elif fmt == "png":
            icon_rank = 2
        elif fmt in ("jpg", "jpeg"):
            icon_rank = 3
        else:
            icon_rank = 4
        if not logo:
            icon_txt = "缺"
        elif s.get("logoWidth"):
            icon_txt = "%d×%d·%s" % (s["logoWidth"], s.get("logoHeight") or 0, fmt or "?")
        else:
            icon_txt = (fmt or "?").upper()
        if logo and fmt == "png":
            icon_txt += "·透明" if alpha else "·不透明"
        _ls = (s.get("logoSource") or "").lower()
        if logo and any(t in _ls for t in ("appicon", "mzstatic", "apple", "googleusercontent", "play-lh")):
            icon_txt += "·App图标"
        issues = []
        if not lic.get("no"):
            issues.append("无网络视听许可证")
        if not logo:
            issues.append("缺图标")
        elif not (ROOT / logo).is_file():
            issues.append("图标文件缺失")
        if s.get("logoWidth") and s.get("logoWidth") < 64:
            issues.append("图标宽度 %dpx < 64" % s["logoWidth"])
        if logo and fmt in ("jpg", "jpeg"):
            issues.append("JPG 图标（优先 SVG / 透明 PNG）")
        elif logo and fmt == "png" and not alpha:
            issues.append("PNG 不透明（优先 SVG / 透明 PNG）")
        elif logo and fmt and fmt not in ("svg", "png"):
            issues.append("图标格式 %s（优先 SVG / 透明 PNG）" % fmt)
        if logo and s.get("logoWidth") and s.get("logoHeight"):
            _w, _h = s["logoWidth"], s["logoHeight"]
            if max(_w, _h) and abs(_w - _h) > max(4, 0.12 * max(_w, _h)):
                issues.append("非方形 %d×%d（App 图标通常 1:1）" % (_w, _h))
        cells = [s.get("id", ""), s.get("name", ""), s.get("domain", ""), "/".join(s.get("types") or []),
                 lic.get("no") or "缺", s.get("ownership") or "—",
                 icon_txt]
        site_fields = {"name": s.get("name", ""), "domain": s.get("domain", ""), "url": s.get("url", ""),
                       "company": s.get("company", ""), "types": "/".join(s.get("types") or []),
                       "description": s.get("description", ""), "ownership": s.get("ownership") or "",
                       "license": lic.get("no") or "", "logoSource": s.get("logoSource", "")}
        icon_rank_of[s.get("id", "")] = icon_rank
        site_items.append(mk(s.get("id", ""), s.get("name", ""), cells, issues,
                             thumb=PREFIX + logo if logo else "", url=s.get("url", ""), src=s.get("logoSource", ""),
                             meta=s.get("company", ""), fields=site_fields))
    kinds.append(kind_obj("site", "site", "网站目录", "data/websites/websites.json：网站与图标、许可证；图标优先 SVG > 透明 PNG > JPG，采用官方 App 图标（图标上不得有广告）", "site id",
                          ["id", "名称", "域名", "类型", "许可证", "所有制", "图标"], site_items))
    for _it in site_items:
        _it["iconRank"] = icon_rank_of.get(_it["id"], 4)

    # ---------- 法规 ----------
    reg_doc = json.loads((ROOT / "data" / "regulations" / "index.json").read_text(encoding="utf-8"))
    reg_items = []
    for r in reg_doc.get("items") or []:
        issues = []
        if r.get("status") == "待核":
            issues.append("时效待核")
        pdf = r.get("pdf") or ""
        md = r.get("md") or ""
        if not (ROOT / "data" / "regulations" / pdf).is_file():
            issues.append("缺 PDF")
        elif r.get("pdfBytes") and (ROOT / "data" / "regulations" / pdf).stat().st_size != r["pdfBytes"]:
            issues.append("PDF 大小与索引不一致")
        if not (ROOT / "data" / "regulations" / md).is_file():
            issues.append("缺 MD")
        cells = [r.get("id", ""), r.get("category", ""), (r.get("title") or "")[:46], r.get("publishedAt", ""),
                 r.get("status", ""), human_bytes(r.get("pdfBytes") or 0), r.get("pdfOrigin", "")]
        reg_items.append(mk(r.get("id", ""), r.get("title", ""), cells, issues,
                            url=r.get("sourceUrl", ""), meta="/".join(r.get("topics") or [])))
    kinds.append(kind_obj("reg", "reg", "法规文件", "data/regulations：用户端法规主库 17 份（服务/设备/播出频段/监督/公共服务），逐份标时效；边界 6 + 法务 21 另存 _reference/", "文号",
                          ["文号", "类别", "标题", "发布日", "状态", "PDF", "形式"], reg_items))

    # ---------- 总局名录快照 ----------
    snap_items = []
    raw_dir = ROOT / "data" / "cnnrta" / "raw" / "2026-09"
    mh, mrows = read_tsv(raw_dir / "manifest.tsv")
    manifest_rows = {dict(zip(mh, r)).get("file"): dict(zip(mh, r)) for r in mrows}
    for path in (sorted(raw_dir.iterdir()) if raw_dir.is_dir() else []):
        if not path.is_file():
            continue
        rel = "data/cnnrta/raw/2026-09/" + path.name
        info = manifest_rows.get(path.name)
        issues = []
        if path.name == "manifest.tsv":
            cells = ["清单", human_bytes(path.stat().st_size), "—", "—", "—"]
            snap_items.append(mk(rel, "manifest.tsv", cells, meta="sha256 / 发布页 / 自述日期"))
            continue
        if not info:
            issues.append("清单里没有这一行")
        elif info.get("bytes") and str(info["bytes"]).isdigit() and int(info["bytes"]) != path.stat().st_size:
            issues.append("大小与清单不一致")
        cells = [info.get("format", "—") if info else "—", human_bytes(path.stat().st_size),
                 (info.get("sha256", "")[:12] if info else "—"), info.get("publishedAt", "—") if info else "—",
                 (info.get("note", "") or "")[:24] if info else "—"]
        snap_items.append(mk(rel, path.name, cells, issues, url=info.get("pageUrl", "") if info else ""))
    kinds.append(kind_obj("snap", "nrta", "名录快照", "data/cnnrta/raw/2026-09：总局原始表与 sha256 清单", "文件名",
                          ["格式", "大小", "sha256", "发布日", "备注"], snap_items))

    # ---------- 候选池 ----------
    def cand(key, label, desc, rel, id_cols, label_cols, show_cols, columns, issue_fn=None, url_col=None, meta=""):
        header, rows = read_tsv(ROOT / rel)
        used = set()
        items = []
        for row in rows:
            d = dict(zip(header, row))
            base = "|".join((d.get(c) or "").strip() for c in id_cols)
            ident = dedupe(base or ("row"), used)
            label_text = " · ".join((d.get(c) or "").strip() for c in label_cols if (d.get(c) or "").strip()) or ident
            issues = issue_fn(d) if issue_fn else []
            cells = [(d.get(c) or "") for c in show_cols]
            items.append(mk(ident, label_text, cells, issues,
                            url=d.get(url_col, "") if url_col else "", meta=meta))
        return kind_obj(key, "cand", label, desc, " | ".join(id_cols), columns, items)

    def issue_if(col, *values):
        return lambda d: [d.get(col, "")] if d.get(col, "") in values else []

    kinds.append(cand("cand_alias", "别名候选", "alias-candidates.tsv：从 IPTV 仓库机械派生的别名候选（未核验）",
                      "data/channels/candidates/alias-candidates.tsv", ["number", "variant"], ["channel", "variant"],
                      ["number", "channel", "variant", "method", "score", "repos", "status"],
                      ["台号", "频道", "候选别名", "方法", "相似度", "仓库", "状态"],
                      issue_if("status", "待核")))
    kinds.append(cand("cand_alias_review", "别名对拍", "alias-review.tsv：834 条机械对拍结果与判定",
                      "data/channels/candidates/alias-review.tsv", ["number", "variant"], ["channel", "variant"],
                      ["number", "channel", "variant", "lcp", "multi_source", "repos", "verdict"],
                      ["台号", "频道", "候选别名", "最长公共前缀", "多源一致", "仓库", "判定"],
                      issue_if("verdict", "待核")))
    kinds.append(cand("cand_hmt", "港澳台候选", "hmt-candidates.tsv：港澳台频道候选 271 条",
                      "data/channels/candidates/hmt-candidates.tsv", ["key", "name"], ["name"],
                      ["name", "key", "region", "repos", "groups"], ["名称", "key", "地区", "仓库", "分组"]))
    kinds.append(cand("cand_local", "地方台候选", "local-candidates.tsv：IPTV 仓库里的地方频道候选 4,267 条",
                      "data/channels/candidates/local-candidates.tsv", ["name", "key", "province"], ["name"],
                      ["name", "key", "province", "tag", "repos", "groups"], ["名称", "key", "省", "标记", "仓库", "分组"],
                      issue_if("tag", "possible-new")))
    kinds.append(cand("cand_freq", "频率待核", "frequency-need-verify.tsv：有频率但来源层级 / 日期不足的频道",
                      "data/channels/candidates/frequency-need-verify.tsv", ["number"], ["name"],
                      ["number", "name", "level", "province", "freqCount", "sourceTier", "issue", "action"],
                      ["台号", "频道", "层级", "省", "频率数", "来源层级", "缺口", "动作"],
                      lambda d: [d.get("issue", "")] if d.get("issue") else [], url_col="sources"))
    kinds.append(cand("cand_logo_gap", "台标缺口候选", "logo-gap.tsv：缺台标频道的候选图（按频道排序）",
                      "data/channels/candidates/logo-gap.tsv", ["number", "url"], ["channel"],
                      ["number", "channel", "repo", "has_logo", "width", "height", "size_check", "note"],
                      ["台号", "频道", "仓库", "已有图", "宽", "高", "尺寸检查", "备注"],
                      issue_if("size_check", "SMALL"), url_col="url"))
    kinds.append(cand("cand_logo_src", "台标来源候选", "logo-source-backfill.tsv：来源 URL 待补的台标候选",
                      "data/channels/candidates/logo-source-backfill.tsv", ["number", "url"], ["channel"],
                      ["number", "channel", "repo", "has_logo", "width", "height", "kind"],
                      ["台号", "频道", "仓库", "已有图", "宽", "高", "格式"], url_col="url"))
    kinds.append(cand("cand_changes", "沿革线索", "guangbomi-changes.tsv：广播迷资讯里抽出的频道级变动线索",
                      "data/channels/candidates/guangbomi-changes.tsv", ["url", "eventDate", "channel"],
                      ["channel", "type"], ["eventDate", "publishDate", "type", "channel", "newName", "number", "province", "evidence"],
                      ["事件日", "发布日", "类型", "频道", "新名", "台号", "省", "原文摘要"], url_col="url"))
    kinds.append(cand("cand_gb_radio", "广播迷·广播", "guangbomi 广播列表快照（层级 3 参考）",
                      "data/channels/candidates/guangbomi-radio.tsv", ["prov", "href"], ["name"],
                      ["prov", "name", "freq", "title"], ["省", "频道", "频率", "站点标题"]))
    kinds.append(cand("cand_gb_tv", "广播迷·电视", "guangbomi 电视列表快照（层级 3 参考）",
                      "data/channels/candidates/guangbomi-tv.tsv", ["prov", "href"], ["name"],
                      ["prov", "name", "href"], ["省", "频道", "详情路径"]))
    kinds.append(cand("cand_gb_vs", "广播迷对拍·广播", "guangbomi-vs-nrta.tsv：广播迷条目与总局名录回溯",
                      "data/channels/candidates/guangbomi-vs-nrta.tsv", ["prov", "href"], ["name"],
                      ["prov", "name", "freq", "verdict", "matchNumber", "matchName"], ["省", "频道", "频率", "判定", "本库台号", "本库名称"]))
    kinds.append(cand("cand_gb_tv_vs", "广播迷对拍·电视", "guangbomi-tv-vs-nrta.tsv：广播迷电视条目与本库回溯",
                      "data/channels/candidates/guangbomi-tv-vs-nrta.tsv", ["prov", "href"], ["name"],
                      ["prov", "name", "verdict", "matchNumber", "matchName", "inLibNoLogo"],
                      ["省", "频道", "判定", "本库台号", "本库名称", "本库无台标"]))
    kinds.append(cand("cand_radio_freq_logo", "台标图面频率", "radio-freq-need-logo-source.tsv：从台标图读出的频率，缺图源 URL",
                      "data/channels/candidates/radio-freq-need-logo-source.tsv", ["number"], ["name"],
                      ["number", "name", "province", "freqs", "text"], ["台号", "频道", "省", "图上频率", "图上文字"]))
    kinds.append(cand("cand_radio_vision", "台标识别结果", "radio-logo-vision.tsv：559 张广播台标的视觉识别结论",
                      "data/channels/candidates/radio-logo-vision.tsv", ["number"], ["name"],
                      ["number", "name", "level", "province", "verdict", "freqs", "suspect"],
                      ["台号", "频道", "层级", "省", "结论", "频率", "疑点"],
                      lambda d: [d.get("suspect") or d.get("why") or ""] if (d.get("suspect") or d.get("why")) else []))
    kinds.append(cand("cand_model_gaps", "机型缺口", "model-gaps.tsv：缺图 / 缺 CPU / 证据 C 的机型清单",
                      "data/devices/candidates/model-gaps.tsv", ["model_id", "missing"], ["model"],
                      ["model_id", "brand", "model", "missing", "suggested_action"], ["model id", "品牌", "型号", "缺口", "建议"]))
    kinds.append(cand("cand_vendor_audit", "供应商盘点", "vendor-logo-audit.tsv：24 张供应商 LOGO 的尺寸 / 透明度盘点",
                      "data/devices/candidates/vendor-logo-audit.tsv", ["brand"], ["brand"],
                      ["brand", "fullName", "px", "alpha", "verdict", "note"], ["brand", "全称", "尺寸", "透明", "判定", "备注"],
                      lambda d: [d.get("verdict") or ""] if d.get("verdict") and d.get("verdict") != "可用" else []))

    # ---------- 发布与文档 ----------
    dist_items = []
    for path in sorted((ROOT / "dist").glob("*")):
        if not path.is_file():
            continue
        rel = "dist/" + path.name
        dist_items.append(mk(rel, path.name, [human_bytes(path.stat().st_size), mtime_str(path)], meta="build.py 产物"))
    kinds.append(kind_obj("dist", "rel", "发布产物", "dist/：全量 JSON、精简列表、JSON Schema（由 build.py 生成）", "文件名",
                          ["大小", "修改日"], dist_items))

    doc_items = []
    for path in sorted((ROOT / "docs").glob("*.md")):
        rel = "docs/" + path.name
        doc_items.append(mk(rel, path.name, [human_bytes(path.stat().st_size), mtime_str(path)],
                            url=PREFIX + rel, meta="文档"))
    kinds.append(kind_obj("doc", "rel", "文档", "docs/：规格、口径、来源与变更记录", "文件路径",
                          ["大小", "修改日"], doc_items))

    kinds = [k for k in kinds if k["key"] in REVIEW_KINDS]
    attach_state(state, kinds)

    domains = [
        {"key": "ch", "label": "频道库", "desc": "频道、别名、频率、播出机构"},
        {"key": "img", "label": "台标", "desc": "台标 raw 与候选图"},
        {"key": "dev", "label": "设备库", "desc": "机型、品牌"},
        {"key": "site", "label": "网站目录", "desc": "在线视频 / 音频 / 直播网站"},
        {"key": "reg", "label": "法规政策", "desc": "总局政策法规与行业标准"},
        {"key": "nrta", "label": "总局名录", "desc": "原始表快照"},
        {"key": "cand", "label": "候选池", "desc": "未核验候选，按来源分列"},
        {"key": "rel", "label": "发布与文档", "desc": "dist 产物与 docs"},
    ]
    domains = [d for d in domains if any(k["domain"] == d["key"] for k in kinds)]
    totals = {"total": 0, "approved": 0, "auto": 0, "todo": 0, "replace": 0, "doubt": 0, "idle": 0, "issues": 0}
    for k in kinds:
        c = counts_of(k["items"])
        k["total"] = len(k["items"])
        k["counts"] = c
        k["issues"] = sum(1 for it in k["items"] if it.get("issues"))
        k["file"] = "review-data/" + k["key"] + ".js"
        k["editFields"] = EDIT_FIELDS.get(k["key"], [])
        k["choices"] = CHOICES.get(k["key"], [])
        for name in ("approved", "auto", "todo", "replace", "doubt", "idle"):
            totals[name] += c[name]
        totals["total"] += k["total"]
        totals["issues"] += k["issues"]
    return {
        "schema": SCHEMA,
        "generatedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "base": base,
        "lockedCount": len(locked),
        "domains": domains,
        "kinds": kinds,
        "totals": totals,
    }


def validate(data, state):
    errors = []
    seen_keys = set()
    for k in data["kinds"]:
        if k["key"] in seen_keys:
            errors.append("类目 key 重复: " + k["key"])
        seen_keys.add(k["key"])
        seen_ids = set()
        for it in k["items"]:
            if it["id"] in seen_ids:
                errors.append("条目 id 重复: " + k["key"] + ":" + it["id"])
            seen_ids.add(it["id"])
    known = {(k["key"] + ":" + it["id"]) for k in data["kinds"] for it in k["items"]}
    orphans = sorted(key for key in state if key not in known)
    return errors, orphans, known


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def data_fingerprint(kinds) -> str:
    ids = {k["key"]: [it["id"] for it in k["items"]] for k in kinds}
    raw = json.dumps(ids, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:8]


def main() -> int:
    global STATE
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--state", default=str(STATE), help="审核状态文件路径")
    args = ap.parse_args()
    STATE = Path(args.state)
    data = build()
    state, _ = load_state()
    errors, orphans, known = validate(data, state)
    totals = data["totals"]
    empty_kinds = [k["key"] for k in data["kinds"] if k["total"] == 0]
    if args.check:
        print("%-20s %-18s %6s %8s %8s %8s %8s %8s %8s" % ("kind", "label", "total", "ok", "auto", "todo", "replace", "doubt", "idle"))
        for k in data["kinds"]:
            c = k["counts"]
            print("%-20s %-18s %6d %8d %8d %8d %8d %8d %8d" % (k["key"], k["label"], k["total"],
                                                            c["approved"], c["auto"], c["todo"], c["replace"], c["doubt"], c["idle"]))
        print("%-20s %-18s %6d %8d %8d %8d %8d %8d %8d" % ("TOTAL", "", totals["total"], totals["approved"],
                                                        totals["auto"], totals["todo"], totals["replace"], totals["doubt"], totals["idle"]))
        print("类目 %d 个 / 条目 %d / 状态标记 %d / 孤儿标记 %d / 已锁定文件 %d"
              % (len(data["kinds"]), totals["total"], len(state), len(orphans), data["lockedCount"]))
        for key in empty_kinds:
            print("WARN 类目为空:", key)
        if STATE_ERROR:
            print("ERROR", STATE_ERROR)
        for e in errors:
            print("ERROR", e)
        for key in orphans:
            print("ORPHAN", key)
        if errors or orphans or STATE_ERROR:
            return 1
        return 0

    if errors:
        for e in errors:
            print("ERROR", e)
        print("生成中止：条目 id 冲突，未写任何文件")
        return 1
    if STATE_ERROR:
        print("ERROR", STATE_ERROR)
        return 1

    OUT_DATA.mkdir(parents=True, exist_ok=True)
    manifest = {k: v for k, v in data.items() if k != "kinds"}
    manifest["kinds"] = [{kk: vv for kk, vv in k.items() if kk != "items"} for k in data["kinds"]]
    manifest["dataBase"] = data_fingerprint(data["kinds"])
    if STATE_ERROR:
        manifest["stateError"] = STATE_ERROR
    for k in data["kinds"]:
        payload = json.dumps(k["items"], ensure_ascii=False, separators=(",", ":"))
        body = ("window.__REVIEW_ITEMS=window.__REVIEW_ITEMS||function(){};\n"
                "window.__REVIEW_ITEMS(" + json.dumps(k["key"]) + "," + payload + ");\n")
        write_atomic(OUT_DATA / (k["key"] + ".js"), body)
    manifest_js = "window.__REVIEW_MANIFEST__=" + json.dumps(manifest, ensure_ascii=False, separators=(",", ":")) + ";\n"
    write_atomic(OUT_DATA / "manifest.js", manifest_js)
    write_atomic(OUT_DATA / "manifest.json", json.dumps(manifest, ensure_ascii=False, separators=(",", ":")) + "\n")
    keep = {k["key"] + ".js" for k in data["kinds"]} | {"manifest.js"}
    for stale in OUT_DATA.glob("*.js"):
        if stale.name not in keep:
            stale.unlink()
    write_atomic(OUT_HTML, TEMPLATE.read_text(encoding="utf-8"))
    size = sum(p.stat().st_size for p in OUT_DATA.glob("*.js"))
    print("写出 %s（%d 类 / %d 项 / 数据 %.1f MB / 数据基线 %s）" % (
        OUT_HTML.relative_to(ROOT).as_posix(), len(data["kinds"]), totals["total"], size / (1 << 20), manifest["dataBase"]))
    print("进度：人工已审核 %d / 机检通过 %d / 待补充 %d / 需更换 %d / 存疑 %d / 未审核 %d（共 %d）" % (
        totals["approved"], totals["auto"], totals["todo"], totals["replace"], totals["doubt"], totals["idle"], totals["total"]))
    for key in empty_kinds:
        print("WARN 类目为空:", key)
    if orphans:
        print("WARN 孤儿标记 %d 条（用 --check 看明细）" % len(orphans))
    return 0

if __name__ == "__main__":
    sys.exit(main())
