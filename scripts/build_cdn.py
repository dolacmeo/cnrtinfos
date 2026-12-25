#!/usr/bin/env python3
"""生成 jsDelivr 使用的 dist 分支负载（自包含孤儿分支）。

分支结构：
    full/    完整版：带缩进的 JSON、未压缩的 CSS / JS
    min/     压缩版：紧凑 JSON、压缩后的 CSS / JS
    images/  图片（台标 PNG + WebP 双份，以及运营商 / 厂商 / 网站 / 图标）
    version.json、README.md、LICENSE、DISCLAIMER.md

full/ 与 min/ 同在分支根下一层，样式表里的 ../images/ 因此可直接解析到分支根 images/，
两个版本的样式表内容除压缩外完全一致。

用法：
    python scripts/build_cdn.py --ref 20261207            # 只生成 tmp/payload
    python scripts/build_cdn.py --ref 20261207 --push     # 生成并推送日期标签与 latest
    python scripts/build_cdn.py --ref 20261207 --no-images --push   # 只放数据与样式表
"""
import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import minify  # noqa: E402  （同目录模块）

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
CDN_ROOT = "https://cdn.jsdelivr.net/gh/{}@{}/"

JSON_FILES = ["cnrtinfos.json", "channels.min.json", "schema.json",
              "tv.json", "radio.json", "logos-tv.json", "logos-radio.json",
              "devices.json", "websites.json"]

# 图片：PNG 与 WebP 双份都发布；raw 原图 159 MB 太大，留在 main 与 Release
IMAGE_GLOBS = [
    "images/channels/matrix/*",          # 雪碧图 + index.json（目录哈希与 Release 包一致）
    "images/channels/x256/*.png",
    "images/channels/x256/*.webp",
    "images/carriers/*",
    "images/devices/*",
    "images/vendors/*",
    "images/websites/*",
    "images/icons/**/*",
]


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def pretty(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def compact(obj) -> str:
    return minify.minify_json(obj)


def rewrite_css(text: str) -> str:
    """raw 原图不在分支里：--file 回落到 x256（两种格式都在）。"""
    import re
    return re.sub(r"images/channels/raw/(\d{10})\.(?:png|svg)",
                  r"images/channels/x256/\1.png", text)


def rewrite_logo_paths(doc: dict, out: Path) -> dict:
    """索引路径改指分支内实际存在的文件（raw 已换成 x256）。"""
    for number, item in doc.get("logos", {}).items():
        item.pop("raw", None)
        png = "images/channels/x256/%s.png" % number
        webp = "images/channels/x256/%s.webp" % number
        if (out / png).is_file():
            item["x256"] = png
            if (out / webp).is_file():
                item["x256Webp"] = webp
    return doc


def branch_readme(version: str, ref: str, repo: str, branch: str, with_images: bool,
                 tv_count: int = 0, radio_count: int = 0) -> str:
    # 产物只以标签发布：latest 是移动指针，日期标签不可变
    base = CDN_ROOT.format(repo, "latest")
    pinned = CDN_ROOT.format(repo, version)
    lines = [
        "# CNRTINFOS 产物快照（%s）" % version,
        "",
        "> 本目录由 scripts/build_cdn.py 生成，请勿手改，也不要合并回 main。",
        "> 完整构建源与历史在 main 分支；本快照以标签 %s 发布，另有 latest 指向最新一版。" % version,
        "",
        "## 两个版本",
        "",
        "| 目录 | 内容 |",
        "|---|---|",
        "| full/ | 完整版：带缩进的 JSON、未压缩的 CSS / JS |",
        "| min/  | 压缩版：紧凑 JSON、压缩后的 CSS / JS |",
        "",
        "两个目录的文件名相同，替换目录名即可切换：",
        "",
        "    " + base + "min/cnrtinfos.css",
        "    " + base + "full/cnrtinfos.css",
        "",
        "## 用法",
        "",
        "    <link rel=\"stylesheet\" href=\"" + base + "min/cnrtinfos.css\">",
        "    <script src=\"" + base + "min/cnrtinfos.js\" defer></script>",
        "",
        "    <span data-cnrt-logo=\"0000000001\" data-cnrt-size=\"lg\"></span>",
        "    <span data-cnrt-channel=\"cctv1.cn\" data-cnrt-label=\"name\"></span>",
        "",
        "## 文件",
        "",
        "| 文件 | 说明 |",
        "|---|---|",
        "| cnrtinfos.css | 台标（雪碧图 / 单图 / 空占位）、Tabler 图标、网站 / 厂商 / 运营商 |",
        "| cnrtinfos.js | 自动挂载脚本，数据文件与本文件同级 |",
        "| tv.json / radio.json | {:,} / {:,} 条分媒体频道数据 |".format(tv_count, radio_count),
        "| logos-tv.json / logos-radio.json | 台标索引（x256 / 雪碧图坐标） |",
        "| devices.json | 设备库：品牌 / LOGO 目录 + 机型详情（含实物图路径） |",
        "| websites.json | 网站目录：名称、域名、图标路径与来源 |",
        "| cnrtinfos.json / channels.min.json / schema.json | 全量、精简与 JSON Schema |",
        "",
    ]
    if with_images:
        lines += [
            "## 图片",
            "",
            "images/ 与 full/、min/ 同级，样式表用 ../images/ 引用：",
            "",
            "- images/channels/matrix/ 雪碧图（PNG + WebP）",
            "- images/channels/x256/ 256 方块图（PNG + WebP，也是 --file 模式的回落）",
            "- images/carriers/、images/vendors/、images/websites/、images/icons/",
            "- images/devices/ 设备机型实物图（devices.json 的 detail.models[].images[] 指向这里）",
            "",
        ]
    else:
        lines += ["本分支不含图片；样式表会回落到占位图。", ""]
    lines += [
        "## 地址",
        "",
        "- 最新（latest）：%s" % base,
        "- 锁定本版（%s）：%s" % (version, pinned),
        "- 刷新缓存：curl https://purge.jsdelivr.net/gh/%s@latest" % repo,
        "",
    ]
    return "\n".join(lines)


def copy_images(out: Path) -> tuple:
    count = 0
    size = 0
    seen = set()
    for pattern in IMAGE_GLOBS:
        for path in sorted(ROOT.glob(pattern)):
            if not path.is_file() or path in seen:
                continue
            seen.add(path)
            target = out / path.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            count += 1
            size += path.stat().st_size
    return count, size


def build_variant(out: Path, variant: str) -> None:
    """full/ 或 min/：同名文件，内容分别是完整版与压缩版。"""
    target = out / variant
    target.mkdir(parents=True, exist_ok=True)
    compact_mode = variant == "min"

    for name in JSON_FILES:
        source = DIST / name
        if not source.exists():
            raise SystemExit("缺少 dist/%s，先跑 python scripts/build_web.py" % name)
        doc = load_json(source)
        if name in ("logos-tv.json", "logos-radio.json"):
            doc = rewrite_logo_paths(doc, out)
        (target / name).write_text(compact(doc) if compact_mode else pretty(doc), encoding="utf-8")

    css_source = DIST / ("cnrtinfos.min.css" if compact_mode else "cnrtinfos.css")
    js_source = DIST / ("cnrtinfos.min.js" if compact_mode else "cnrtinfos.js")
    for source, name in ((css_source, "cnrtinfos.css"), (js_source, "cnrtinfos.js")):
        if not source.exists():
            raise SystemExit("缺少 dist/%s，先跑 python scripts/build_web.py" % source.name)
        text = source.read_text(encoding="utf-8")
        if name.endswith(".css"):
            text = rewrite_css(text)
        (target / name).write_text(text, encoding="utf-8")


def build_payload(out: Path, version: str, ref: str, repo: str,
                  with_images: bool = True) -> dict:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    for variant in ("full", "min"):
        build_variant(out, variant)

    image_count = image_bytes = 0
    if with_images:
        image_count, image_bytes = copy_images(out)

    tv = load_json(DIST / "tv.json")["stats"]
    radio = load_json(DIST / "radio.json")["stats"]
    version_doc = {
        "schema": "cnrtinfos/dist/v1",
        "version": version,
        "assetRef": ref,
        "repo": repo,
        "generatedAt": load_json(DIST / "tv.json").get("generatedAt"),
        "base": CDN_ROOT.format(repo, "latest"),
        "variants": {
            "full": CDN_ROOT.format(repo, "latest") + "full/",
            "min": CDN_ROOT.format(repo, "latest") + "min/",
        },
        "tagged": {
            "full": CDN_ROOT.format(repo, version) + "full/",
            "min": CDN_ROOT.format(repo, version) + "min/",
        },
        "images": with_images,
        "stats": {
            "tv": tv["channels"],
            "radio": radio["channels"],
            "logos": tv["logos"] + radio["logos"],
            "logoMissing": tv["logoMissing"] + radio["logoMissing"],
            "imageFiles": image_count,
        },
        "files": JSON_FILES + ["cnrtinfos.css", "cnrtinfos.js"],
    }
    (out / "version.json").write_text(pretty(version_doc), encoding="utf-8")
    (out / "README.md").write_text(
        branch_readme(version, ref, repo, "latest", with_images, tv["channels"], radio["channels"]),
        encoding="utf-8")
    for name in ("LICENSE", "DISCLAIMER.md"):
        source = ROOT / name
        if source.exists():
            shutil.copy2(source, out / name)
    version_doc["_imageBytes"] = image_bytes
    return version_doc


def commit_message(version: str, ref: str, since: str | None = None) -> str:
    try:
        import release_notes
        body = release_notes.build(version, since)
    except Exception as exc:
        return "dist: %s\n\n说明生成失败：%s\n" % (version, exc)
    lines = []
    for line in body.splitlines():
        if line.startswith("# "):
            lines.append(line[2:].strip())
        elif line.startswith("## "):
            lines.append(line[3:].strip())
        else:
            lines.append(line)
    return "\n".join(lines).strip() + "\n"


def remote_url() -> str:
    result = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT,
                            capture_output=True, text=True, check=True)
    return result.stdout.strip()


def git_config(key: str, fallback: str) -> str:
    result = subprocess.run(["git", "config", key], cwd=ROOT, capture_output=True, text=True)
    return (result.stdout.strip() or fallback)


def remote_branches(origin: str) -> list:
    result = subprocess.run(["git", "ls-remote", "--heads", origin],
                            cwd=ROOT, capture_output=True, text=True)
    out = []
    for line in result.stdout.splitlines():
        if "\trefs/heads/" in line:
            out.append(line.split("\trefs/heads/", 1)[1].strip())
    return out


def push_tags(out: Path, version: str, ref: str, local_branch: str = "payload",
              since: str | None = None) -> None:
    """只推标签，不留远端分支：产物提交由日期标签与 latest 引用即可。"""
    run = lambda args: subprocess.run(args, cwd=out, check=True)
    if not (out / ".git").is_dir():
        run(["git", "init", "-b", local_branch, "-q"])
    run(["git", "config", "user.name", git_config("user.name", "CNRTINFOS")])
    run(["git", "config", "user.email", git_config("user.email", "noreply@github.com")])
    run(["git", "config", "core.compression", "9"])
    run(["git", "add", "-A"])
    message_file = out.parent / ("%s-commit-message.txt" % out.name)
    message_file.write_text(commit_message(version, ref, since), encoding="utf-8")
    run(["git", "commit", "-q", "-F", str(message_file)])

    origin = remote_url()
    remotes = subprocess.run(["git", "remote"], cwd=out, capture_output=True, text=True).stdout.split()
    if "origin" in remotes:
        run(["git", "remote", "set-url", "origin", origin])
    else:
        run(["git", "remote", "add", "origin", origin])

    run(["git", "tag", "-f", "-a", version, "-m", "CNRTINFOS %s 产物快照" % version])
    run(["git", "tag", "-f", "-a", "latest", "-m", "CNRTINFOS 最新产物（指向 %s）" % version])
    run(["git", "push", "--force", "origin",
         "refs/tags/%s:refs/tags/%s" % (version, version),
         "refs/tags/latest:refs/tags/latest"])

    # 历史上用过的产物分支一并清理：只保留标签
    for stale in ("dist", "cdn"):
        if stale in remote_branches(origin):
            subprocess.run(["git", "push", "origin", ":refs/heads/%s" % stale],
                           cwd=ROOT, check=False)
            print("removed remote branch: %s" % stale)

    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=out,
                          capture_output=True, text=True).stdout.strip()
    print("tags pushed: %s + latest (%s); no remote branch" % (version, head))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="20261207")
    ap.add_argument("--ref", default="main", help="提供版本快照的 git 标签或分支")
    ap.add_argument("--repo", default="dolacmeo/cnrtinfos")
    ap.add_argument("--out", default="tmp/payload")
    ap.add_argument("--no-images", action="store_true", help="不把图片放进分支")
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--since", default=None, help="上一版 main 提交；交给 release_notes 列出「本版变化」")
    args = ap.parse_args()

    if not (DIST / "cnrtinfos.css").exists():
        print("缺少 dist/cnrtinfos.css，先跑 python scripts/build_web.py", file=sys.stderr)
        return 1
    out = ROOT / args.out
    if (out / ".git").exists():
        out = out.with_name("%s-%d" % (out.name, int(time.time())))
    doc = build_payload(out, args.version, args.ref, args.repo, not args.no_images)
    files = [p for p in out.rglob("*") if p.is_file()]
    total = sum(p.stat().st_size for p in files)
    print("dist payload: %s (%d files, %.1f MB; images %d files / %.1f MB)" % (
        out.relative_to(ROOT).as_posix(), len(files), total / 1024 / 1024,
        doc["stats"]["imageFiles"], doc.pop("_imageBytes", 0) / 1024 / 1024))
    if args.push:
        push_tags(out, args.version, args.ref, since=args.since)
    return 0


if __name__ == "__main__":
    sys.exit(main())
