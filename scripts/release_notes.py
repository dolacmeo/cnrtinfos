#!/usr/bin/env python3
"""发布说明的唯一来源：dist 分支提交信息、Release 正文、RELEASE_NOTES.md 都从这里生成。"""
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"

CDN = "https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@{}"

# Release 包与产物分支不带 raw 原图（159 MB）：这些文件里的 raw 引用改指 x256。
# package_release.py 与 build_cdn.py 共用这两个定义，保证清单 / 提交信息与实际文件一致。
RAW_RE = re.compile(r"images/channels/raw/(\d{10})\.(?:png|svg)")
PACKED_TEXT_FILES = {
    "dist/cnrtinfos.css",
    "dist/cnrtinfos.min.css",
    "dist/logos-tv.json",
    "dist/logos-radio.json",
}


def localise(text: str) -> str:
    return RAW_RE.sub(r"images/channels/x256/\1.png", text)


def packaged_bytes(name: str, path: Path) -> bytes:
    """清单口径的实际发布内容：打包时会改写 raw 引用的文件按改写后的文本算。"""
    if name in PACKED_TEXT_FILES:
        return localise(path.read_text(encoding="utf-8")).encode("utf-8")
    return path.read_bytes()

# 最小嵌入清单（doplayer-fixlist R-9）：dist/ 全部文件 + 样式表引用的图片 + 校验脚本。
# 目录按「每个文件的 sha256 清单」聚合出一个 sha256，算法见 embed_digest_note()。
EMBED_DIRS = [
    "images/channels/x256",
    "images/channels/matrix",
    "images/carriers",
    "images/vendors",
    "images/websites",
    "images/devices",
    "images/icons",
]
EMBED_FILES = [
    "scripts/validate.py",
]


def load(name: str):
    return json.loads((DIST / name).read_text(encoding="utf-8"))


def stats() -> dict:
    tv = load("tv.json")["stats"]
    radio = load("radio.json")["stats"]
    logos_tv = load("logos-tv.json")["stats"]
    logos_radio = load("logos-radio.json")["stats"]
    devices = load("devices.json")
    websites = load("websites.json")
    return {"tv": tv, "radio": radio, "logosTv": logos_tv, "logosRadio": logos_radio,
            "devices": devices["stats"], "deviceDetail": devices["detail"]["stats"],
            "websites": websites["stats"], "generatedAt": load("cnrtinfos.json")["generatedAt"]}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def manifest_lines(root: Path) -> list:
    """目录内每个文件的 sha256 与相对路径，格式同 sha256sum，按路径排序。"""
    lines = []
    for path in sorted(root.rglob("*")):
        if path.is_file():
            lines.append("%s  %s" % (sha256_file(path), path.relative_to(ROOT).as_posix()))
    return lines


def embed_digest_note() -> str:
    return ("目录的 sha256 = 目录内每个文件的 sha256 加相对路径两列（与 sha256sum 清单同格式）"
            "按路径排序、以换行连接后再取 sha256；不带结尾换行。")


def embed_hash_caveat() -> str:
    packed = "、".join("dist/" + name.split("/", 1)[1] for name in sorted(PACKED_TEXT_FILES))
    return ("清单的哈希按 **Release 包内字节** 计算：%s 在打包时已把 raw 台标路径改写为 x256，"
            "对 main 或日期标签里的 dist 直接校验这 4 个文件会不一致；目录 sha256 也以 Release 包为准"
            "（产物快照可能不含 matrix/index.json 等非图片文件）。" % packed)


def embed_entries() -> list:
    """最小嵌入清单：路径、文件数、字节、sha256。"""
    entries = []
    for path in sorted(DIST.iterdir()):
        if path.is_file():
            name = "dist/" + path.name
            data = packaged_bytes(name, path)
            entries.append({"path": name, "files": 1,
                            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    for rel in EMBED_DIRS:
        root = ROOT / rel
        if not root.is_dir():
            continue
        lines = manifest_lines(root)
        size = sum(p.stat().st_size for p in root.rglob("*") if p.is_file())
        digest = hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()
        entries.append({"path": rel + "/", "files": len(lines), "bytes": size, "sha256": digest})
    for rel in EMBED_FILES:
        path = ROOT / rel
        if path.is_file():
            entries.append({"path": rel, "files": 1,
                            "bytes": path.stat().st_size, "sha256": sha256_file(path)})
    return entries


def embed_manifest_text() -> str:
    """sha256sum -c 可直接校验的逐文件清单（覆盖 dist/ 与 images/，解压 Release 包即可校验）。"""
    lines = []
    for path in sorted(DIST.iterdir()):
        if path.is_file():
            name = "dist/" + path.name
            data = packaged_bytes(name, path)
            lines.append("%s  %s" % (hashlib.sha256(data).hexdigest(), name))
    for rel in EMBED_DIRS:
        lines.extend(manifest_lines(ROOT / rel))
    return "\n".join(lines) + "\n"


def human_bytes(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return "%.1f %s" % (value, unit)
        value /= 1024
    return "%.1f GB" % value


def embed_section() -> list:
    entries = embed_entries()
    total_files = sum(entry["files"] for entry in entries)
    total_bytes = sum(entry["bytes"] for entry in entries)
    lines = [
        "## 最小嵌入清单",
        "",
        "只取下面这些文件就是一个完整可用的静态产物（dist/ 与 images/ 必须同级，见 README「关键约束」）。",
        "逐文件清单见 Release 附件 EMBED-MANIFEST.txt（覆盖 dist/ 与 images/），解压 Release 包后可直接 sha256sum -c 校验。",
        embed_digest_note(),
        embed_hash_caveat(),
        "",
        "| 文件 / 目录 | 文件数 | 大小 | sha256 |",
        "|---|---:|---:|---|",
    ]
    for entry in entries:
        lines.append("| %s | %d | %s | %s |" % (
            entry["path"], entry["files"], human_bytes(entry["bytes"]), entry["sha256"]))
    lines += [
        "",
        "合计 %d 个文件 / %s。images/devices/ 是机型实物图，只做品牌选择时可以不带；"
        "images/channels/raw/ 不在清单内（只随 cnrtinfos-logos-*.zip 与 main 分支提供）。"
        % (total_files, human_bytes(total_bytes)),
        "",
        "scripts/validate.py 不在 Release 包里：请从 main 分支（与本版对应的提交）取，sha256 见上表；"
        "日期标签只是产物快照，不含 scripts/。",
        "用完跑 python scripts/validate.py：退出码 0 即产物可用（不写盘、不联网）。",
        "",
    ]
    return lines


def main_commits(since: str | None) -> list:
    """main 分支自上版以来的提交标题；无上版时返回空列表。"""
    if not since:
        return []
    result = subprocess.run(["git", "log", "--no-merges", "--pretty=%s", "%s..HEAD" % since],
                            cwd=ROOT, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode != 0 or result.stdout is None:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def build(version: str, since_commit: str | None = None) -> str:
    s = stats()
    tv, radio = s["tv"], s["radio"]
    total = tv["channels"] + radio["channels"]
    logos = tv["logos"] + radio["logos"]
    changes = main_commits(since_commit)
    missing_radio = [c for c in load("radio.json")["channels"] if not c.get("frequencies")]
    missing_radio_hmt = sum(1 for c in missing_radio
                            if (c.get("region") or {}).get("province") in ("台湾", "香港", "澳门"))

    lines = [
        "# CNRTINFOS %s" % version,
        "",
        "中国广播电视信息库 %s 版：频道名录、唯一 ID、台标、广播频率、运营商与设备品牌。" % version,
        "**不含任何直播源、播放地址或鉴权信息。**",
        "",
        "## 本版内容",
        "",
        "- 频道记录 **%d** 条（电视 %d + 广播 %d，在播 %d / 已停播 %d）" % (
            total, tv["channels"], radio["channels"],
            tv["active"] + radio["active"], tv["closed"] + radio["closed"]),
        "- 台标 **%d** 张（电视 %d / 广播 %d），缺口 %d 个（电视 %d / 广播 %d，允许长期空缺）" % (
            logos, tv["logos"], radio["logos"],
            tv["logoMissing"] + radio["logoMissing"], tv["logoMissing"], radio["logoMissing"]),
        "- 广播频率 **%d** 条，覆盖 %d 个广播频道" % (radio["frequencyEntries"], radio["frequencies"]),
        "- 分媒体节目数据：tv.json、radio.json；台标索引：logos-tv.json、logos-radio.json",
        "- 样式表与脚本：cnrtinfos.css、cnrtinfos.js（台标 / 图标 / 网站 / 厂商 / 运营商）",
        "- 雪碧图 %d 组 / %d 格（电视 %d 组、广播 %d 组）" % (
            s["logosTv"]["sprites"] + s["logosRadio"]["sprites"],
            s["logosTv"]["spriteTiles"] + s["logosRadio"]["spriteTiles"],
            s["logosTv"]["sprites"], s["logosRadio"]["sprites"]),
        "- 设备库：devices.json（%d 个品牌 / %d 个型号，含机型详情 %d 品牌 / %d 机型 / %d 张实物图）" % (
            s["devices"]["brands"], s["devices"]["models"],
            s["deviceDetail"]["brands"], s["deviceDetail"]["models"],
            s["deviceDetail"]["withImages"]),
        "- 网站目录：websites.json（%d 个站点，含图标路径与来源）" % s["websites"]["sites"],
        "- 图片资源：256 方块图与雪碧图（PNG + WebP）、运营商 / 设备商 / 网站 / 图标",
        "- 产物快照提供两个版本：full/（带缩进 JSON + 未压缩 CSS / JS）与 min/（紧凑 JSON + 压缩 CSS / JS）",
        "",
        "## 本版变化",
        "",
    ]
    if changes:
        lines += ["- %s" % item for item in changes]
    else:
        lines.append("- 本版按日期标签发布产物快照；未提供 --since，未列出上版以来的 main 提交")
    lines += [
        "",
        "## 覆盖率",
        "",
        "| 指标 | 电视 | 广播 | 合计 |",
        "|---|---:|---:|---:|",
        "| 频道 | %d | %d | %d |" % (tv["channels"], radio["channels"], total),
        "| 台标 | %d（%.2f%%） | %d（%.2f%%） | %d（%.2f%%） |" % (
            tv["logos"], tv["logoRate"], radio["logos"], radio["logoRate"],
            logos, logos * 100.0 / total),
        "| 频率 | — | %d（%.2f%%） | %d 条 |" % (
            radio["frequencies"], radio["frequencies"] * 100.0 / radio["channels"],
            radio["frequencyEntries"]),
        "",
        "## 在线调用",
        "",
        "    %s" % (CDN.format("latest") + "/min/cnrtinfos.css"),
        "    %s" % (CDN.format("latest") + "/min/cnrtinfos.js"),
        "    %s" % (CDN.format("latest") + "/full/cnrtinfos.css"),
        "    %s" % (CDN.format(version) + "/min/cnrtinfos.css"),
        "    %s" % (CDN.format(version) + "/min/devices.json"),
        "",
        "## 附件",
        "",
        "- cnrtinfos-%s.zip：数据、样式表、脚本，以及雪碧图 / 台标 / 网站 / 厂商 / 运营商 / 图标 / 设备照片" % version,
        "- cnrtinfos-logos-%s.zip：README 与台标原图（images/channels/raw/）" % version,
        "- SHA256SUMS.txt：两个 zip 与 EMBED-MANIFEST.txt 的 sha256",
        "- EMBED-MANIFEST.txt：最小嵌入清单的逐文件 sha256（sha256sum -c 可直接校验）",
        "",
        "## 已知缺口",
        "",
        "- %d 个频道无公开台标（电视 %d / 广播 %d），按 docs/decisions.md 允许长期空缺，不生成假图；" % (
            tv["logoMissing"] + radio["logoMissing"], tv["logoMissing"], radio["logoMissing"]),
        "- %d 个广播频道暂无频率（大陆 28 / 港澳台 39）；" % (
            radio["channels"] - radio["frequencies"],
            len(missing_radio) - missing_radio_hmt, missing_radio_hmt),
        "- 总局频率表自述更新至 2016-09-30，增量靠省局 / 台站官网补录，逐条带来源层级。",
        "",
    ]
    lines += embed_section()
    lines += [
        "数据基准：总局名录截至 2026-11-30；本版产物生成日 %s。详细口径见 docs/web-assets.md。"
        % s["generatedAt"],
        "",
    ]
    return "\n".join(lines)
