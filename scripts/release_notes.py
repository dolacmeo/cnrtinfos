#!/usr/bin/env python3
"""发布说明的唯一来源：dist 分支提交信息、Release 正文、RELEASE_NOTES.md 都从这里生成。"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"

CDN = "https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@{}"


def load(name: str):
    return json.loads((DIST / name).read_text(encoding="utf-8"))


def stats() -> dict:
    tv = load("tv.json")["stats"]
    radio = load("radio.json")["stats"]
    logos_tv = load("logos-tv.json")["stats"]
    logos_radio = load("logos-radio.json")["stats"]
    return {"tv": tv, "radio": radio, "logosTv": logos_tv, "logosRadio": logos_radio}


def main_commits(since: str | None) -> list:
    """main 分支自上版以来的提交标题；无上版时返回空列表。"""
    if not since:
        return []
    result = subprocess.run(["git", "log", "--no-merges", "--pretty=%s", "%s..HEAD" % since],
                            cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def build(version: str, since_commit: str | None = None) -> str:
    s = stats()
    tv, radio = s["tv"], s["radio"]
    total = tv["channels"] + radio["channels"]
    logos = tv["logos"] + radio["logos"]
    changes = main_commits(since_commit)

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
        "- 图片资源：256 方块图与雪碧图（PNG + WebP）、运营商 / 设备商 / 网站 / 图标",
        "- 产物分支 dist 提供两个版本：full/（带缩进 JSON + 未压缩 CSS / JS）与 min/（紧凑 JSON + 压缩 CSS / JS）",
        "",
        "## 本版变化",
        "",
    ]
    if changes:
        lines += ["- %s" % item for item in changes]
    else:
        lines.append("- 首个按日期发布的版本：新增分媒体节目数据、台标索引、样式表与页面脚本，"
                     "dist 分支改为自包含产物分支")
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
        "    %s" % (CDN.format("dist") + "/min/cnrtinfos.css"),
        "    %s" % (CDN.format("dist") + "/min/cnrtinfos.js"),
        "    %s" % (CDN.format("dist") + "/full/cnrtinfos.css"),
        "    %s" % (CDN.format(version) + "/min/cnrtinfos.css"),
        "    %s" % (CDN.format("latest") + "/min/cnrtinfos.css"),
        "",
        "## 附件",
        "",
        "- cnrtinfos-%s.zip：数据、样式表、脚本，以及雪碧图 / 台标 / 网站 / 厂商 / 运营商 / 图标" % version,
        "- cnrtinfos-logos-%s.zip：README 与台标原图（images/channels/raw/）" % version,
        "",
        "## 已知缺口",
        "",
        "- %d 个频道无公开台标（电视 %d / 广播 %d），按 docs/decisions.md 允许长期空缺，不生成假图；" % (
            tv["logoMissing"] + radio["logoMissing"], tv["logoMissing"], radio["logoMissing"]),
        "- %d 个广播频道暂无频率（大陆 28 / 港澳台 39）；" % (
            radio["channels"] - radio["frequencies"]),
        "- 总局频率表自述更新至 2016-09-30，增量靠省局 / 台站官网补录，逐条带来源层级。",
        "",
        "数据基准：总局名录截至 2026-11-30；本版产物生成日 2026-12-06。详细口径见 docs/web-assets.md。",
        "",
    ]
    return "\n".join(lines)
