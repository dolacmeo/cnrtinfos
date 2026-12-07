#!/usr/bin/env python3
"""打包 GitHub Release 附件。

产物（tmp/release/）：
    cnrtinfos-<版本>.zip          数据 / 样式表 / 脚本 / 雪碧图 / 台标 / 品牌图标
    cnrtinfos-logos-<版本>.zip    README + 台标原图 images/channels/raw/
    RELEASE_NOTES.md              Release 正文
    SHA256SUMS.txt                校验和（两个 zip + 最小嵌入清单）
    EMBED-MANIFEST.txt            最小嵌入清单的逐文件 sha256（sha256sum -c 可直接校验）

用法：
    python scripts/package_release.py --version 1.0.0
"""
import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
RELEASE = ROOT / "tmp" / "release"

sys.path.insert(0, str(ROOT / "scripts"))
import release_notes as notes_module  # noqa: E402  （同目录模块；确定性文本改写与清单共用）

WEB_FILES = [
    "dist/cnrtinfos.json",
    "dist/channels.min.json",
    "dist/schema.json",
    "dist/tv.json",
    "dist/radio.json",
    "dist/logos-tv.json",
    "dist/logos-radio.json",
    "dist/devices.json",
    "dist/websites.json",
    "dist/cnrtinfos.css",
    "dist/cnrtinfos.js",
    "dist/cnrtinfos.min.css",
    "dist/cnrtinfos.min.js",
    "web/cnrtinfos.base.css",
    "web/cnrtinfos.js",
    "docs/web-assets.md",
    "docs/data-model.md",
    "docs/id-spec.md",
    "docs/logo-spec.md",
    "docs/devices-sources.md",
    "docs/websites.md",
    "docs/scripts.md",
    "docs/decisions.md",
    "README.md",
    "LICENSE",
    "DISCLAIMER.md",
]

WEB_DIRS = [
    "images/channels/matrix",
    "images/channels/x256",
    "images/carriers",
    "images/devices",
    "images/vendors",
    "images/websites",
    "images/icons",
]

# 台标包只放 README 与 raw 原图目录
LOGO_DIRS = [
    "images/channels/raw",
]

LOGO_FILES = [
    "README.md",
]

def add_file(zf: zipfile.ZipFile, path: Path) -> None:
    if path.exists() and path.is_file():
        zf.write(path, path.relative_to(ROOT).as_posix())


def add_dir(zf: zipfile.ZipFile, rel: str) -> None:
    root = ROOT / rel
    if not root.is_dir():
        return
    for path in sorted(root.rglob("*")):
        if path.is_file():
            zf.write(path, path.relative_to(ROOT).as_posix())


def build_zip(target: Path, files: list, dirs: list) -> int:
    count = 0
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
        for rel in files:
            path = ROOT / rel
            if not (path.exists() and path.is_file()):
                continue
            if rel in notes_module.PACKED_TEXT_FILES:
                zf.writestr(rel, notes_module.localise(path.read_text(encoding="utf-8")))
            else:
                zf.write(path, rel)
            count += 1
        for rel in dirs:
            for path in sorted((ROOT / rel).rglob("*")):
                if path.is_file():
                    zf.write(path, path.relative_to(ROOT).as_posix())
                    count += 1
    return count


def verify_web_zip(target: Path) -> list:
    """压缩包内自洽性：样式表的 ../images/ 与台标索引的路径都要能在包里解析。"""
    problems = []
    with zipfile.ZipFile(target) as zf:
        names = set(zf.namelist())
        css = zf.read("dist/cnrtinfos.css").decode("utf-8")
        for ref in set(re.findall(r'url\("([^"]+)"\)', css)):
            if ref.startswith("data:"):
                continue
            # 样式表在 dist/ 里，../images/ 解析到包根（与 dist/ 同级）
            path = ref[3:] if ref.startswith("../") else "dist/" + ref
            if path not in names:
                problems.append("css: %s" % ref)
        for name in ("dist/logos-tv.json", "dist/logos-radio.json"):
            doc = json.loads(zf.read(name))
            for number, item in doc["logos"].items():
                for key in ("raw", "x256"):
                    if key in item and item[key] not in names:
                        problems.append("%s %s %s" % (name, number, key))
        devices = json.loads(zf.read("dist/devices.json"))
        for brand in devices.get("brands") or []:
            logo = brand.get("logo")
            if logo and logo not in names:
                problems.append("devices: %s" % logo)
        for model in (devices.get("detail") or {}).get("models") or []:
            for image in model.get("images") or []:
                path = image.get("path")
                if path and path not in names:
                    problems.append("devices: %s %s" % (model.get("id"), path))
        websites = json.loads(zf.read("dist/websites.json"))
        for site in websites.get("sites") or []:
            logo = site.get("logo")
            if logo and logo not in names:
                problems.append("websites: %s" % logo)
    return problems


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def human(size: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return "%.1f %s" % (size, unit)
        size /= 1024
    return "%.1f GB" % size


def legacy_release_notes(version: str, tv: dict, radio: dict, logos_tv: dict, logos_radio: dict) -> str:
    total = tv["channels"] + radio["channels"]
    return "\n".join([
        "# CNRTINFOS %s" % version,
        "",
        "中国广播电视信息库：频道名录、唯一 ID、台标、广播频率、运营商与设备品牌。",
        "**不含任何直播源、播放地址或鉴权信息。**",
        "",
        "## 本版内容",
        "",
        "- 频道记录 **%d** 条（电视 %d + 广播 %d，在播 %d / 已停播 %d）" % (
            total, tv["channels"], radio["channels"],
            tv["active"] + radio["active"], tv["closed"] + radio["closed"]),
        "- 台标 **%d** 张（电视 %d / 广播 %d），缺口 %d 个（电视 %d / 广播 %d，允许长期空缺）" % (
            tv["logos"] + radio["logos"], tv["logos"], radio["logos"],
            tv["logoMissing"] + radio["logoMissing"], tv["logoMissing"], radio["logoMissing"]),
        "- 分媒体节目数据：dist/tv.json、dist/radio.json",
        "- 台标索引：dist/logos-tv.json、dist/logos-radio.json（raw / x256 / 雪碧图坐标）",
        "- 样式表与脚本：dist/cnrtinfos.css、dist/cnrtinfos.js（台标 / 图标 / 网站 / 厂商 / 运营商）",
        "- 广播频率 **%d** 条，覆盖 %d 个广播频道" % (radio["frequencyEntries"], radio["frequencies"]),
        "- 雪碧图 %d 组 / %d 格（电视 %d 组、广播 %d 组）" % (
            logos_tv["stats"]["sprites"] + logos_radio["stats"]["sprites"],
            logos_tv["stats"]["spriteTiles"] + logos_radio["stats"]["spriteTiles"],
            logos_tv["stats"]["sprites"], logos_radio["stats"]["sprites"]),
        "",
        "## 附件",
        "",
        "- cnrtinfos-%s.zip：数据、样式表、脚本，以及雪碧图 / 台标 / 网站 / 厂商 / 运营商 / 图标资源" % version,
        "- cnrtinfos-logos-%s.zip：README 与台标原图（images/channels/raw/）" % version,
        "",
        "## 在线调用（jsDelivr）",
        "",
        "    https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/cnrtinfos.css",
        "    https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/cnrtinfos.js",
        "    https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@%s/dist/tv.json" % version,
        "",
        "## 覆盖率",
        "",
        "| 指标 | 电视 | 广播 | 合计 |",
        "|---|---:|---:|---:|",
        "| 频道 | %d | %d | %d |" % (tv["channels"], radio["channels"], total),
        "| 台标 | %d（%.2f%%） | %d（%.2f%%） | %d（%.2f%%） |" % (
            tv["logos"], tv["logoRate"], radio["logos"], radio["logoRate"],
            tv["logos"] + radio["logos"], (tv["logos"] + radio["logos"]) * 100.0 / total),
        "| 频率 | — | %d（%.2f%%） | %d |" % (
            radio["frequencies"], radio["frequencies"] * 100.0 / radio["channels"],
            radio["frequencyEntries"]),
        "",
        "详细口径与用法见 docs/web-assets.md。数据基准：总局名录截至 2026-11-30，生成日 2026-12-07。",
        "",
        "## 已知缺口",
        "",
        "- 523 个频道无公开台标（电视 218 / 广播 305），按 docs/decisions.md 允许长期空缺，不生成假图；",
        "- 67 个广播频道暂无频率（大陆 28 / 港澳台 39）；",
        "- 总局频率表自述更新至 2016-09-30，增量靠省局 / 台站官网补录，逐条带来源层级。",
        "",
    ])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="20261207")
    ap.add_argument("--out", default="tmp/release")
    ap.add_argument("--since", default=None, help="上一版 main 提交；给出后「本版变化」列出自该提交以来的 main 提交")
    args = ap.parse_args()

    for name in ("tv.json", "radio.json", "logos-tv.json", "logos-radio.json"):
        if not (DIST / name).exists():
            print("缺少 dist/%s，先跑 python scripts/build_web.py" % name, file=sys.stderr)
            return 1

    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    tv = json.loads((DIST / "tv.json").read_text(encoding="utf-8"))["stats"]
    radio = json.loads((DIST / "radio.json").read_text(encoding="utf-8"))["stats"]
    logos_tv = json.loads((DIST / "logos-tv.json").read_text(encoding="utf-8"))
    logos_radio = json.loads((DIST / "logos-radio.json").read_text(encoding="utf-8"))

    targets = {}
    web_zip = out / ("cnrtinfos-%s.zip" % args.version)
    web_count = build_zip(web_zip, WEB_FILES, WEB_DIRS)
    targets[web_zip.name] = (web_count, web_zip)
    logos_zip = out / ("cnrtinfos-logos-%s.zip" % args.version)
    logos_count = build_zip(logos_zip, LOGO_FILES, LOGO_DIRS)
    targets[logos_zip.name] = (logos_count, logos_zip)

    problems = verify_web_zip(web_zip)
    if problems:
        print("压缩包自洽性检查失败（%d 处），前 10 条：" % len(problems), file=sys.stderr)
        for item in problems[:10]:
            print("  " + item, file=sys.stderr)
        return 1
    print("压缩包自洽性：样式表与台标索引的路径全部可解析")

    notes = notes_module.build(args.version, args.since)
    (out / "RELEASE_NOTES.md").write_text(notes, encoding="utf-8")
    manifest_path = out / "EMBED-MANIFEST.txt"
    manifest_path.write_text(notes_module.embed_manifest_text(), encoding="utf-8")

    lines = []
    for name, (count, path) in targets.items():
        lines.append("%s  %s" % (sha256(path), name))
        print("wrote %s (%d files, %s)" % (path.relative_to(ROOT).as_posix(), count, human(path.stat().st_size)))
    lines.append("%s  %s" % (sha256(manifest_path), manifest_path.name))
    manifest_lines = len(manifest_path.read_text(encoding="utf-8").splitlines())
    print("wrote %s (%d files, %s)" % (manifest_path.relative_to(ROOT).as_posix(),
                                       manifest_lines,
                                       human(manifest_path.stat().st_size)))
    (out / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("release notes: %s" % (out / "RELEASE_NOTES.md").relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
