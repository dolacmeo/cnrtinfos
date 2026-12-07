#!/usr/bin/env python3
"""CNRTINFOS 构建：data/channels + 素材 → dist。

源文件（唯一真源，改数据请改这里，不要手改 dist）：
    data/channels/channels.json      频道表
    data/channels/broadcasters.json  播出机构（取 prefecture 段）
    data/provider/carriers.json     运营商
    data/devices/brands.json         设备品牌 / LOGO 目录（品牌与型号）
    data/devices/models.json         设备机型详情库
    data/websites/websites.json      网站目录（名称、域名、图标路径与来源）
    images/channels/raw/*.png|*.svg  台标（文件名 = 台号，10 位；SVG 优先）
    data/cnnrta/*.json                 总局名录快照（仅登记来源）

产物：
    dist/cnrtinfos.json    全量
    dist/channels.min.json 精简
    dist/schema.json       JSON Schema
    dist/devices.json      设备库（品牌 / LOGO 目录 + 机型详情）
    dist/websites.json     网站目录（供嵌入方取平台 LOGO）

用法：
    python scripts/build.py                 # 重建
    python scripts/build.py --check         # 只比对提交物与源是否一致（CI 用）
    python scripts/build.py --date 2026-11-30
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NORM = ROOT / "data" / "channels"
DIST = ROOT / "dist"
RAW = ROOT / "data" / "cnnrta"
CARRIERS = ROOT / "data" / "provider" / "carriers.json"
DEVICES = ROOT / "data" / "devices"
WEBSITES = ROOT / "data" / "websites" / "websites.json"
LOGO_RAW = ROOT / "images" / "channels" / "raw"

SCHEMA_ID = "cnrtinfos/v1"
SCHEMA_DEVICES = "cnrtinfos/devices/v1"
SCHEMA_DEVICE_MODELS = "cnrtinfos/devices/models/v1"
SCHEMA_WEBSITES = "cnrtinfos/websites/v1"
TV_CATEGORIES = ["general", "news", "sports", "movie", "kids", "education", "business",
                 "science", "culture", "agriculture", "shopping", "paid", "other"]
RADIO_CATEGORIES = ["general", "news", "traffic", "music", "business", "culture", "life",
                    "agriculture", "education", "sports", "elder", "ethnic", "paid", "other"]
ID_RULE = ("台号 = [区划6][类型1][编号3]：中央 / 大陆 / 港澳台 10 位（编号 3 位）；"
           "区划为 GB/T 2260 码（港澳台 710000 / 810000 / 820000），"
           "类型 0=电视 1=广播；编号 001-799 普通 / 800-899 购物 / 900-999 付费仅用于中央与大陆块，"
           "港澳台不设段。id 为域名式字符串，形如 cctv1.cn，一经发布不再变更。")


def load_channels() -> list:
    return json.loads((NORM / "channels.json").read_text(encoding="utf-8"))["channels"]


def load_broadcasters() -> list:
    payload = json.loads((NORM / "broadcasters.json").read_text(encoding="utf-8"))
    return [{
        "province": item.get("Province"),
        "level": item.get("Level"),
        "name": item.get("Name"),
        "license": item.get("License"),
        "tvCount": item.get("TvCount"),
        "radioCount": item.get("RadioCount"),
    } for item in payload.get("prefecture", [])]


def load_carriers() -> list:
    payload = json.loads(CARRIERS.read_text(encoding="utf-8"))
    return [{
        "code": item.get("code"),
        "name": item.get("name"),
        "shortName": item.get("shortName"),
        "logo": item.get("logo"),
    } for item in payload.get("carriers", [])]


def logo_files(directory: Path) -> list:
    if not directory.is_dir():
        return []
    # raw 允许 SVG（首选）或 PNG；同一台号两种格式只计一次
    return sorted({p.stem for p in directory.glob("*.png") if p.is_file()} |
                  {p.stem for p in directory.glob("*.svg") if p.is_file()})


def attach_logos(channels: list) -> tuple:
    """dist 不存台标路径：三态统一按「images/channels/<state>/<台号>.png」约定由使用方取文件；raw 额外允许 .svg。"""
    raw = set(logo_files(LOGO_RAW))
    out = []
    for ch in channels:
        ch = dict(ch)
        ch.pop("logos", None)
        out.append(ch)
    return out, len(raw)


def nrta_sources() -> list:
    """sources 段：解析快照 + 每份原始表（取自 raw/<月>/manifest.tsv，带总局发布日与表内自述日期）。"""
    snaps = sorted(RAW.glob("*.json")) if RAW.is_dir() else []
    out = [{"id": f"nrta-{p.stem}", "title": "广电总局名录快照",
            "fetchedAt": p.stem, "path": f"data/cnnrta/{p.name}"} for p in snaps]
    raw_root = RAW / "raw"
    if not raw_root.is_dir():
        return out
    for manifest in sorted(raw_root.glob("*/manifest.tsv")):
        month = manifest.parent.name
        with manifest.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                stem = row["file"].rsplit(".", 1)[0]
                item = {
                    "id": f"nrta-{month}-{stem}",
                    "title": row["title"],
                    "fetchedAt": row.get("internalDate") or row.get("publishedAt") or month,
                    "path": f"data/cnnrta/raw/{month}/{row['file']}",
                }
                page = (row.get("pageUrl") or "").strip()
                if page.startswith(("http://", "https://")):
                    item["url"] = page
                published = (row.get("publishedAt") or "").strip()
                if published:
                    item["publishedAt"] = published
                out.append(item)
    return out


def build_document(date: str) -> dict:
    channels, logo_count = attach_logos(load_channels())
    tv = sum(1 for c in channels if c.get("mediaType") == "tv")
    radio = sum(1 for c in channels if c.get("mediaType") == "radio")
    return {
        "schema": SCHEMA_ID,
        "generatedAt": date,
        "sources": nrta_sources(),
        "stats": {"channels": len(channels), "tv": tv, "radio": radio, "logos": logo_count},
        "idRule": ID_RULE,
        "broadcasters": load_broadcasters(),
        "carriers": load_carriers(),
        "channels": channels,
    }


def build_min(doc: dict) -> dict:
    channels = [{
        "id": ch["id"],
        "number": ch["number"],
        "name": ch["name"],
        "mediaType": ch["mediaType"],
        "level": ch.get("level"),
        "gb": (ch.get("region") or {}).get("gb"),
    } for ch in doc["channels"]]
    return {"schema": doc["schema"], "generatedAt": doc["generatedAt"],
            "count": len(channels), "channels": channels}


def build_devices(date: str) -> dict:
    """设备库发布物：品牌 / LOGO 目录（brands.json）+ 机型详情库（models.json）。

    两段各自保留源 schema（brands.json 为 cnrtinfos/devices/v1，models.json 为
    cnrtinfos/devices/models/v1），原样组装、不改字段；只补 generatedAt 与顶层排序。
    """
    brands = json.loads((DEVICES / "brands.json").read_text(encoding="utf-8"))
    models = json.loads((DEVICES / "models.json").read_text(encoding="utf-8"))
    return {
        "schema": SCHEMA_DEVICES,
        "generatedAt": date,
        "updatedAt": brands.get("updatedAt"),
        "note": brands.get("note"),
        "evidenceDoc": brands.get("evidenceDoc"),
        "logoSpec": brands.get("logoSpec"),
        "stats": brands.get("stats"),
        "carriers": brands.get("carriers", []),
        "brands": brands.get("brands", []),
        "models": brands.get("models", []),
        "carrierModels": brands.get("carrierModels", []),
        "sources": brands.get("sources", []),
        "detail": {
            "schema": models.get("schema"),
            "updatedAt": models.get("updatedAt"),
            "description": models.get("description"),
            "fieldNotes": models.get("fieldNotes"),
            "stats": models.get("stats"),
            "brands": models.get("brands", []),
            "models": models.get("models", []),
            "sources": models.get("sources", []),
        },
    }


def build_websites(date: str) -> dict:
    """网站目录发布物：名称、域名、图标路径与来源，站点记录原样发布。"""
    doc = json.loads(WEBSITES.read_text(encoding="utf-8"))
    sites = doc.get("sites", [])
    types: dict = {}
    for site in sites:
        for kind in site.get("types") or []:
            types[kind] = types.get(kind, 0) + 1
    return {
        "schema": SCHEMA_WEBSITES,
        "generatedAt": date,
        "updatedAt": doc.get("updatedAt"),
        "note": doc.get("note"),
        "licenseNote": doc.get("licenseNote"),
        "stats": {
            "sites": len(sites),
            "withLogo": sum(1 for site in sites if site.get("logo")),
            "types": {kind: types[kind] for kind in sorted(types)},
        },
        "sites": sites,
    }


def source_schema() -> dict:
    return {"type": "object", "required": ["id", "title"],
            "properties": {"id": {"type": "string"}, "title": {"type": "string"},
                           "url": {"type": "string"}, "type": {"type": "string"}}}


def device_models_schema() -> dict:
    """机型详情库（data/devices/models.json）的片段定义。"""
    hardware = {"type": "object", "properties": {
        "cpu": {"type": ["string", "null"]}, "cpuCores": {"type": ["string", "null"]},
        "gpu": {"type": ["string", "null"]}, "ram": {"type": ["string", "null"]},
        "rom": {"type": ["string", "null"]}, "wifi": {"type": ["string", "null"]},
        "ethernet": {"type": ["string", "null"]},
        "ports": {"type": "array", "items": {"type": "string"}},
        "resolution": {"type": ["string", "null"]},
        "videoDecode": {"type": ["string", "null"]}}}
    image = {"type": "object", "required": ["path"], "properties": {
        "path": {"type": "string"}, "sourceUrl": {"type": ["string", "null"]},
        "pageUrl": {"type": ["string", "null"]}, "caption": {"type": ["string", "null"]},
        "kind": {"type": ["string", "null"]}}}
    model = {"type": "object", "required": ["id", "brand", "model"], "properties": {
        "id": {"type": "string"}, "brand": {"type": "string"},
        "brandName": {"type": "string"}, "brandEn": {"type": "string"},
        "model": {"type": "string"},
        "aliases": {"type": "array", "items": {"type": "string"}},
        "series": {"type": ["string", "null"]},
        "carrierNote": {"type": ["string", "null"]},
        "type": {"enum": ["iptv", "ott", "cable", "converter"]},
        "carriers": {"type": "array",
                     "items": {"enum": ["cm", "ct", "cu", "cbn", "other"]}},
        "releaseDate": {"type": ["string", "integer", "null"]},
        "productionPeriod": {"type": ["string", "null"]},
        "status": {"enum": ["active", "legacy", "unknown"]},
        "system": {"type": "object"},
        "hardware": hardware,
        "images": {"type": "array", "items": image},
        "notes": {"type": "string"},
        "evidenceLevel": {"enum": ["A", "B", "C"]},
        "confidence": {"enum": ["high", "medium", "low"]},
        "dataCompleteness": {"type": "number"},
        "variants": {"type": "array", "items": {"type": "object"}},
        "refs": {"type": "array", "items": {"type": "string"}}}}
    brand = {"type": "object", "required": ["code", "name"], "properties": {
        "code": {"type": "string"}, "name": {"type": "string"},
        "nameEn": {"type": "string"}, "fullName": {"type": "string"},
        "type": {"enum": ["vendor", "operator"]},
        "carrier": {"type": ["string", "null"]},
        "website": {"type": ["string", "null"]},
        "logo": {"type": ["string", "null"]},
        "modelCount": {"type": "integer"}}}
    return {
        "type": "object",
        "required": ["schema", "brands", "models"],
        "properties": {
            "schema": {"const": SCHEMA_DEVICE_MODELS},
            "updatedAt": {"type": "string"},
            "description": {"type": "string"},
            "fieldNotes": {"type": "object"},
            "stats": {"type": "object"},
            "brands": {"type": "array", "items": brand},
            "models": {"type": "array", "items": model},
            "sources": {"type": "array", "items": source_schema()},
        },
    }


def devices_schema() -> dict:
    """dist/devices.json（cnrtinfos/devices/v1）的完整定义。"""
    brand = {"type": "object", "required": ["code", "name", "type"], "properties": {
        "code": {"type": "string"}, "name": {"type": "string"},
        "nameEn": {"type": "string"}, "fullName": {"type": "string"},
        "type": {"enum": ["vendor", "operator"]},
        "carrier": {"type": ["string", "null"]},
        "website": {"type": ["string", "null"]},
        "logo": {"type": ["string", "null"]},
        "logoSource": {"type": ["string", "null"]},
        "status": {"type": "string"},
        "evidenceLevel": {"type": ["string", "null"]},
        "evidenceRefs": {"type": ["array", "null"], "items": {"type": "string"}}}}
    carrier = {"type": "object", "required": ["code", "name"], "properties": {
        "code": {"type": "string"}, "name": {"type": "string"},
        "boxBrand": {"type": "string"}, "formerBoxBrand": {"type": "string"},
        "aliases": {"type": "array", "items": {"type": "string"}}}}
    model = {"type": "object", "required": ["id", "brand", "model"], "properties": {
        "id": {"type": "string"}, "brand": {"type": "string"},
        "model": {"type": "string"}, "series": {"type": ["string", "null"]},
        "cpu": {"type": ["string", "null"]},
        "carriers": {"type": "array",
                     "items": {"enum": ["cm", "ct", "cu", "cbn", "other"]}},
        "notes": {"type": ["string", "null"]},
        "refs": {"type": "array", "items": {"type": "string"}}}}
    carrier_model = {"type": "object", "required": ["id", "carrier", "model"], "properties": {
        "id": {"type": "string"}, "carrier": {"type": "string"},
        "model": {"type": "string"}, "name": {"type": "string"},
        "vendors": {"type": "array", "items": {"type": "string"}},
        "vendorCodes": {"type": "array", "items": {"type": "string"}},
        "notes": {"type": "string"}, "refs": {"type": "array", "items": {"type": "string"}}}}
    return {
        "type": "object",
        "required": ["schema", "generatedAt", "brands", "carriers", "models", "sources"],
        "properties": {
            "schema": {"const": SCHEMA_DEVICES},
            "generatedAt": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
            "updatedAt": {"type": "string"},
            "note": {"type": "string"},
            "evidenceDoc": {"type": "string"},
            "logoSpec": {"type": "object"},
            "stats": {"type": "object"},
            "carriers": {"type": "array", "items": carrier},
            "brands": {"type": "array", "items": brand},
            "models": {"type": "array", "items": model},
            "carrierModels": {"type": "array", "items": carrier_model},
            "sources": {"type": "array", "items": source_schema()},
            "detail": device_models_schema(),
        },
    }


def websites_schema() -> dict:
    """dist/websites.json（cnrtinfos/websites/v1）的完整定义。"""
    site = {"type": "object",
            "required": ["id", "name", "domain", "url", "types", "logo"],
            "properties": {
                "id": {"type": "string"}, "name": {"type": "string"},
                "domain": {"type": "string"}, "url": {"type": "string"},
                "company": {"type": "string"},
                "types": {"type": "array", "minItems": 1,
                          "items": {"enum": ["video", "audio", "live"]}},
                "description": {"type": "string"},
                "logo": {"type": "string"},
                "logoFormat": {"enum": ["png", "svg"]},
                "logoWidth": {"type": ["integer", "null"]},
                "logoHeight": {"type": ["integer", "null"]},
                "logoSource": {"type": "string"},
                "logoNote": {"type": "string"},
                "networkLicense": {"type": "object"},
                "ownership": {"enum": ["state", "state-invested", "private"]},
                "ownershipNote": {"type": "string"}}}
    return {
        "type": "object",
        "required": ["schema", "generatedAt", "sites"],
        "properties": {
            "schema": {"const": SCHEMA_WEBSITES},
            "generatedAt": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
            "updatedAt": {"type": "string"},
            "note": {"type": "string"},
            "licenseNote": {"type": "string"},
            "stats": {"type": "object", "properties": {
                "sites": {"type": "integer"},
                "withLogo": {"type": "integer"},
                "types": {"type": "object"}}},
            "sites": {"type": "array", "items": site},
        },
    }


def channel_schema() -> dict:
    props = {
        "id": {"type": "string", "pattern": r"^[a-z0-9]+(?:-[a-z0-9]+)*\.[a-z]{2,5}$"},
        "number": {"type": "string", "pattern": "^[0-9]{10}$"},
        "name": {"type": "string", "minLength": 1},
        "nameHans": {"type": "string", "minLength": 1},
        "aliases": {"type": "array", "items": {"type": "string"}},
        "group": {"type": "string", "minLength": 1},
        "groupHans": {"type": "string", "minLength": 1},
        "mediaType": {"enum": ["tv", "radio"]},
        "category": {"type": "string"},
        "level": {"enum": ["central", "province", "city", "county"]},
        "status": {"enum": ["active", "closed"]},
        "region": {"type": "object", "required": ["province", "gb"],
                   "properties": {"province": {"type": "string"},
                                  "gb": {"type": "string", "pattern": "^[0-9]{6}$"}}},
        "license": {"type": ["string", "null"]},
        "quality": {"type": ["object", "null"], "properties": {
            "max": {"enum": ["SD", "HD", "4K", "8K"]},
            "variants": {"type": "array", "items": {"enum": ["SD", "HD", "4K", "8K"]}},
            "simulcast": {"type": "boolean"}}},
        "frequencies": {"type": "array", "items": {
            "type": "object", "required": ["band", "value"],
            "properties": {"band": {"enum": ["FM", "AM", "MW", "SW", "DAB"]},
                           "value": {"type": "number"},
                           "unit": {"type": "string"},
                           "city": {"type": "string"}}}},
        "languages": {"type": "array", "items": {"type": "string"}},

        "refs": {"type": "object"},
    }
    category_rules = []
    for media, cats in (("tv", TV_CATEGORIES), ("radio", RADIO_CATEGORIES)):
        category_rules.append({
            "if": {"properties": {"mediaType": {"const": media}}},
            "then": {"properties": {"category": {"enum": cats}}},
        })
    return {
        "type": "object",
        "required": ["id", "number", "name", "mediaType", "category", "level", "status", "region"],
        "properties": props,
        "allOf": category_rules,
    }


def build_schema() -> dict:
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "$id": "https://raw.githubusercontent.com/dolacmeo/cnrtinfos/main/dist/schema.json",
        "title": "CNRTINFOS",
        "type": "object",
        "required": ["schema", "generatedAt", "channels"],
        "properties": {
            "schema": {"const": SCHEMA_ID},
            "generatedAt": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
            "sources": {"type": "array", "items": {
                "type": "object", "required": ["id", "title"],
                "properties": {"id": {"type": "string"}, "title": {"type": "string"},
                               "url": {"type": "string"}, "fetchedAt": {"type": "string"},
                               "publishedAt": {"type": "string"}, "path": {"type": "string"}}}},
            "stats": {"type": "object", "properties": {
                "channels": {"type": "integer"}, "tv": {"type": "integer"},
                "radio": {"type": "integer"}, "logos": {"type": "integer"}}},
            "idRule": {"type": "string"},
            "broadcasters": {"type": "array", "items": {
                "type": "object", "required": ["name"],
                "properties": {
                    "province": {"type": "string"}, "level": {"type": "string"},
                    "name": {"type": "string"},
                    "license": {"type": ["string", "null"]},
                    "tvCount": {"type": ["integer", "null"]},
                    "radioCount": {"type": ["integer", "null"]}}}},
            "carriers": {"type": "array", "items": {
                "type": "object", "required": ["code", "name"],
                "properties": {"code": {"type": "string"}, "name": {"type": "string"},
                               "shortName": {"type": "string"},
                               "logo": {"type": ["string", "null"]}}}},
            "channels": {"type": "array", "items": channel_schema()},
        },
        # 只增：同版本的 devices.json / websites.json 定义放在 definitions 里，
        # 根节点仍是 cnrtinfos.json 的 schema，互不影响。
        "definitions": {
            "devices": devices_schema(),
            "websites": websites_schema(),
        },
    }


def dump(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def targets(date: str) -> dict:
    doc = build_document(date)
    return {"cnrtinfos.json": doc, "channels.min.json": build_min(doc), "schema.json": build_schema(),
            "devices.json": build_devices(date), "websites.json": build_websites(date)}


def diff_summary(committed: dict, fresh: dict) -> list:
    keys = sorted(set(committed) | set(fresh))
    return [k for k in keys if committed.get(k) != fresh.get(k)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只比对不写盘")
    ap.add_argument("--date", default=None, help="pin generatedAt，默认取提交物里的日期")
    args = ap.parse_args()
    existing = json.loads((DIST / "cnrtinfos.json").read_text(encoding="utf-8"))
    date = args.date or existing.get("generatedAt") or ""
    if args.check:
        bad = 0
        for name, fresh in targets(date).items():
            path = DIST / name
            committed = json.loads(path.read_text(encoding="utf-8"))
            if committed == fresh:
                print(f"OK   {name}")
                continue
            bad += 1
            print(f"DIFF {name}: {diff_summary(committed, fresh)}")
        print(f"check done: {'clean' if bad == 0 else f'{bad} file(s) differ'}")
        return 0 if bad == 0 else 1
    for name, obj in targets(args.date or date).items():
        path = DIST / name
        path.write_text(dump(obj), encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
