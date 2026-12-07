#!/usr/bin/env python3
"""CNRTINFOS Web 产物：分媒体频道数据、台标索引、样式表、页面脚本。

源（只读）：
    dist/cnrtinfos.json                    全量频道数据（先跑 scripts/build.py）
    images/channels/raw/*.png|svg          台标原图（文件名 = 台号）
    images/channels/x256/*.png             256 方块图
    images/channels/matrix/index.json      雪碧图索引
    images/websites/、images/vendors/、images/carriers/
    images/icons/tabler-icons/{outline,filled}
    data/websites/websites.json
    data/devices/brands.json
    data/provider/carriers.json
    web/cnrtinfos.base.css、web/cnrtinfos.js

产物：
    dist/tv.json / dist/radio.json         分媒体频道数据
    dist/logos-tv.json / logos-radio.json  分媒体台标索引（含雪碧图坐标）
    dist/cnrtinfos.css                     频道台标 + 图标 + 网站 / 厂商 / 运营商
    dist/cnrtinfos.js                      自动挂载脚本

用法：
    python scripts/build_web.py            # 重建
    python scripts/build_web.py --check    # 只比对
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
RAW = ROOT / "images" / "channels" / "raw"
X256 = ROOT / "images" / "channels" / "x256"
MATRIX = ROOT / "images" / "channels" / "matrix"
WEB = ROOT / "web"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import minify  # noqa: E402  （同目录模块，需先设置 sys.path）
ICONS = ROOT / "images" / "icons" / "tabler-icons"

SCHEMA_SET = "cnrtinfos/channel-set/v1"
SCHEMA_LOGOS = "cnrtinfos/logos/v1"
MEDIA_NAMES = {"tv": "电视", "radio": "广播"}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def scan_raw() -> dict:
    """台号 -> 相对路径；同一台号 SVG 优先。"""
    out = {}
    if not RAW.is_dir():
        return out
    for path in sorted(RAW.iterdir()):
        if not path.is_file() or path.suffix.lower() not in (".png", ".svg"):
            continue
        stem = path.stem
        if stem not in out or path.suffix.lower() == ".svg":
            out[stem] = rel(path)
    return out


def scan_x256() -> dict:
    out = {}
    if X256.is_dir():
        for path in sorted(X256.glob("*.png")):
            if path.is_file():
                out[path.stem] = rel(path)
    return out


def scan_logo_dir(directory: Path) -> dict:
    out = {}
    if not directory.is_dir():
        return out
    for path in sorted(directory.iterdir()):
        if path.is_file() and path.suffix.lower() in (".png", ".svg", ".webp", ".jpg"):
            out.setdefault(path.stem, rel(path))
    return out


def media_stats(channels: list, raw: dict, x256: dict) -> dict:
    levels = Counter(c.get("level") for c in channels)
    cats = Counter(c.get("category") for c in channels)
    status = Counter(c.get("status") for c in channels)
    with_logo = [c for c in channels if c["number"] in raw or c["number"] in x256]
    with_freq = [c for c in channels if c.get("frequencies")]
    return {
        "channels": len(channels),
        "active": status.get("active", 0),
        "closed": status.get("closed", 0),
        "levels": {k: levels[k] for k in sorted(levels)},
        "categories": {k: cats[k] for k in sorted(cats)},
        "frequencies": len(with_freq),
        "frequencyEntries": sum(len(c.get("frequencies") or []) for c in channels),
        "logos": len(with_logo),
        "logoMissing": len(channels) - len(with_logo),
        "logoRate": round(len(with_logo) * 100.0 / len(channels), 2) if channels else 0.0,
        "vectorLogos": sum(1 for c in channels if str(raw.get(c["number"], "")).endswith(".svg")),
    }


def build_set(full: dict, media: str, raw: dict, x256: dict) -> dict:
    channels = [c for c in full["channels"] if c.get("mediaType") == media]
    return {
        "schema": SCHEMA_SET,
        "mediaType": media,
        "generatedAt": full.get("generatedAt"),
        "stats": media_stats(channels, raw, x256),
        "idRule": full.get("idRule"),
        "sources": full.get("sources", []),
        "channels": channels,
    }


def build_logos(full: dict, media: str, raw: dict, x256: dict, sprite_doc: dict) -> dict:
    channels = [c for c in full["channels"] if c.get("mediaType") == media]
    groups = {k: v for k, v in sprite_doc.get("groups", {}).items() if k.startswith(media + "-")}
    tiles = {}
    for name, group in groups.items():
        for number, tile in group.get("tiles", {}).items():
            tiles[number] = (name, tile)

    logos = {}
    missing = []
    for ch in channels:
        number = ch["number"]
        raw_path = raw.get(number)
        x256_path = x256.get(number)
        if not raw_path and not x256_path:
            missing.append(number)
            continue
        item = {"id": ch["id"], "name": ch["name"]}
        if raw_path:
            item["raw"] = raw_path
        if x256_path:
            item["x256"] = x256_path
        if number in tiles:
            group_name, tile = tiles[number]
            item["sprite"] = {
                "group": group_name,
                "x": tile["x"],
                "y": tile["y"],
                "w": tile.get("w", sprite_doc.get("cell", 256)),
                "h": tile.get("h", sprite_doc.get("cell", 256)),
            }
        logos[number] = item

    return {
        "schema": SCHEMA_LOGOS,
        "mediaType": media,
        "generatedAt": full.get("generatedAt"),
        "stats": {
            "channels": len(channels),
            "withLogo": len(logos),
            "missing": len(missing),
            "spriteTiles": len([n for n in logos if "sprite" in logos[n]]),
            "sprites": len(groups),
        },
        "sprite": {
            "cell": sprite_doc.get("cell", 256),
            "cols": sprite_doc.get("cols", 16),
            "groups": {
                k: {
                    "file": g.get("file"),
                    "webp": g.get("webp"),
                    "cols": g.get("cols"),
                    "rows": g.get("rows"),
                    "count": g.get("count"),
                } for k, g in groups.items()
            },
        },
        "logos": logos,
        "missing": missing,
    }


def sprite_rule(number: str, item: dict, raw: dict, x256: dict, sprite_doc: dict, groups: dict):
    """单条频道规则：雪碧图坐标 + 单图 / 256 图回退。"""
    parts = []
    tile = None
    if number in groups:
        tile = groups[number]
    if tile:
        group = tile["group"]
        group_info = sprite_doc["groups"][group]
        cols = group_info.get("cols") or 16
        rows = group_info.get("rows") or 1
        tx = tile["x"] // (group_info.get("cell", 256) or 256)
        ty = tile["y"] // (group_info.get("cell", 256) or 256)
        px = 0.0 if cols <= 1 else round(tx * 100.0 / (cols - 1), 4)
        py = 0.0 if rows <= 1 else round(ty * 100.0 / (rows - 1), 4)
        parts.append('--cnrt-sprite:url("../%s")' % group_info["file"])
        parts.append("--cnrt-sprite-size:calc(%d * 100%%) calc(%d * 100%%)" % (cols, rows))
        parts.append("--cnrt-sprite-pos:%s%% %s%%" % (fmt(px), fmt(py)))
    else:
        fallback = item.get("raw") or item.get("x256")
        if fallback:
            parts.append('--cnrt-sprite:url("../%s")' % fallback)
            parts.append("--cnrt-sprite-size:contain")
            parts.append("--cnrt-sprite-pos:center")
    if item.get("raw"):
        parts.append('--cnrt-file:url("../%s")' % item["raw"])
    if item.get("x256"):
        parts.append('--cnrt-x256:url("../%s")' % item["x256"])
    return ".cnrt-ch-%s{%s}" % (number, ";".join(parts))


def fmt(value: float) -> str:
    text = ("%.4f" % value).rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def css_header(full: dict) -> str:
    # 版本号 = 产物生成日（YYYYMMDD），与 README 的版本号规则一致
    version = str(full.get("generatedAt") or "").replace("-", "")
    return (
        "/*!\n"
        " * CNRTINFOS 图标与频道台标样式表 %s\n"
        " * 由 scripts/build_web.py 生成，请勿手改；源文件在 web/。\n"
        " * 数据日期：%s；频道台标 %d 张（电视 %d / 广播 %d）。\n"
        " * 资源路径相对本文件：../images/…\n"
        " */\n\n"
    ) % (version, full.get("generatedAt"), full["stats"].get("logos", 0),
         full["stats"].get("tv", 0), full["stats"].get("radio", 0))


def build_css(full: dict, sets: dict, logo_docs: dict, raw: dict, x256: dict,
              sprite_doc: dict, groups: dict, sites: list, vendors: dict, carriers: list,
              carriers_dark: dict, outlined: list, filled: list) -> str:
    base = (WEB / "cnrtinfos.base.css").read_text(encoding="utf-8")
    out = [css_header(full), base, "\n"]

    tv = sets["tv"]["stats"]
    radio = sets["radio"]["stats"]
    out.append("/* ===== 频道台标：电视 %d 条（有图 %d）/ 广播 %d 条（有图 %d） ===== */\n\n"
               % (tv["channels"], tv["logos"], radio["channels"], radio["logos"]))

    all_logos = {}
    for media in ("tv", "radio"):
        all_logos.update(logo_docs[media]["logos"])
    for number in sorted(all_logos):
        out.append(sprite_rule(number, all_logos[number], raw, x256, sprite_doc, groups))
        out.append("\n")

    out.append("\n/* ===== 网站图标（%d 个） ===== */\n\n" % len(sites))
    for site in sites:
        sid = site.get("id")
        logo = site.get("logo")
        if not sid or not logo:
            continue
        out.append('.cnrt-site-%s{--cnrt-site:url("../%s")}\n' % (sid, logo))

    out.append("\n/* ===== 设备商标志（%d 个） ===== */\n\n" % len(vendors))
    for code in sorted(vendors):
        out.append('.cnrt-vendor-%s{--cnrt-vendor:url("../%s")}\n' % (code, vendors[code]))

    out.append("\n/* ===== 运营商标志（%d 个，含深色版） ===== */\n\n" % len(carriers))
    for item in carriers:
        code = item.get("code")
        if not code:
            continue
        light = item.get("logo")
        if not light:
            continue
        dark = carriers_dark.get(code)
        rule = '--cnrt-carrier:url("../%s")' % light
        if dark:
            rule += ';--cnrt-carrier-dark:url("../%s")' % dark
        out.append(".cnrt-carrier-%s{%s}\n" % (code, rule))

    out.append("\n/* ===== Tabler 图标：线性 %d / 实心 %d ===== */\n\n" % (len(outlined), len(filled)))
    for name in outlined:
        out.append('.cnrt-i-%s{--cnrt-mask:url("../%s")}\n'
                   % (name, rel(ICONS / "outline" / (name + ".svg"))))
    for name in filled:
        out.append('.cnrt-i-%s-filled{--cnrt-mask:url("../%s")}\n'
                   % (name, rel(ICONS / "filled" / (name + ".svg"))))

    return "".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只比对不写盘")
    args = ap.parse_args()

    full_path = DIST / "cnrtinfos.json"
    if not full_path.exists():
        print("缺少 dist/cnrtinfos.json，先跑 python scripts/build.py", file=sys.stderr)
        return 1
    full = load_json(full_path)
    raw = scan_raw()
    x256 = scan_x256()
    sprite_doc = load_json(MATRIX / "index.json") if (MATRIX / "index.json").exists() else {"cell": 256, "cols": 16, "groups": {}}

    groups = {}
    for name, group in sprite_doc.get("groups", {}).items():
        for number, tile in group.get("tiles", {}).items():
            groups[number] = {"group": name, "x": tile["x"], "y": tile["y"]}

    sets = {media: build_set(full, media, raw, x256) for media in ("tv", "radio")}
    logo_docs = {media: build_logos(full, media, raw, x256, sprite_doc) for media in ("tv", "radio")}

    sites = [s for s in load_json(ROOT / "data" / "websites" / "websites.json").get("sites", [])
             if s.get("logo") and (ROOT / s["logo"]).exists()]
    brands = load_json(ROOT / "data" / "devices" / "brands.json")
    vendor_map = scan_logo_dir(ROOT / "images" / "vendors")
    carriers = load_json(ROOT / "data" / "provider" / "carriers.json").get("carriers", [])
    outlined = sorted(p.stem for p in (ICONS / "outline").glob("*.svg"))
    filled = sorted(p.stem for p in (ICONS / "filled").glob("*.svg"))

    carriers_dark = {}
    for item in carriers:
        code = item.get("code")
        for ext in (".svg", ".png"):
            path = ROOT / "images" / "carriers" / (code + "-dark" + ext)
            if path.exists():
                carriers_dark[code] = rel(path)
                break

    css = build_css(full, sets, logo_docs, raw, x256, sprite_doc, groups, sites,
                    vendor_map, carriers, carriers_dark, outlined, filled)
    js = (WEB / "cnrtinfos.js").read_text(encoding="utf-8")

    targets = {
        "tv.json": dump(sets["tv"]),
        "radio.json": dump(sets["radio"]),
        "logos-tv.json": dump(logo_docs["tv"]),
        "logos-radio.json": dump(logo_docs["radio"]),
        "cnrtinfos.css": css,
        "cnrtinfos.js": js,
        # 压缩版：dist 分支直接使用，仓库里也留一份便于核对
        "cnrtinfos.min.css": minify.minify_css(css) + "\n",
        "cnrtinfos.min.js": minify.minify_js(js),
    }

    if args.check:
        bad = 0
        for name, text in targets.items():
            path = DIST / name
            if not path.exists():
                print("MISS %s" % name)
                bad += 1
            elif path.read_text(encoding="utf-8") != text:
                print("DIFF %s" % name)
                bad += 1
            else:
                print("OK   %s" % name)
        print("check done: %s" % ("clean" if bad == 0 else "%d file(s) differ" % bad))
        return 0 if bad == 0 else 1

    for name, text in targets.items():
        (DIST / name).write_text(text, encoding="utf-8")
        print("wrote dist/%s (%.1f KB)" % (name, len(text.encode("utf-8")) / 1024))

    print("channels: tv=%d radio=%d | logos: tv=%d radio=%d | sites=%d vendors=%d carriers=%d icons=%d+%d"
          % (sets["tv"]["stats"]["channels"], sets["radio"]["stats"]["channels"],
             sets["tv"]["stats"]["logos"], sets["radio"]["stats"]["logos"],
             len(sites), len(vendor_map), len(carriers), len(outlined), len(filled)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
