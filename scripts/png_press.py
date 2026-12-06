#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地批量图片压缩（TinyPNG 式，纯 Pillow，无外部依赖）。

为什么本地做：免费在线服务会**强制缩小尺寸**（实测 4096 宽被缩到 2715~3511），
雪碧图的分格坐标随之失效；本地做可以严格保持画布尺寸与网格。

用法：
    # 批量压缩：调色板量化（0 = 无损），可选缩放与 WebP
    python scripts/png_press.py press --src images/channels/x256 --dst out --colors 256 --webp
    python scripts/png_press.py press --src images/channels/matrix --dst out --colors 128 --scale 0.75

    # 大图分片（按行切）、保留清单；压缩后可原样拼回
    python scripts/png_press.py split --src some.png --rows 4 --dst tmp/split
    python scripts/png_press.py merge --src tmp/split --dst out.png

    # 只统计不写盘
    python scripts/png_press.py press --src DIR --dry-run

压缩口径：
    1. 可选等比缩放（--scale）；
    2. --colors N：PNG 转 ≤N 色调色板（保留 alpha），等价 pngquant 的思路；
       --colors 0 表示无损，只做 zlib 优化；
    3. WebP 由同一张图编码（q92）；
    4. 全部去掉元数据（EXIF/ICC）。
"""
import argparse
import io
import json
import sys
from pathlib import Path

from PIL import Image

SUFFIXES = (".png", ".webp", ".jpg", ".jpeg")


def open_rgba(path: Path) -> Image.Image:
    im = Image.open(path)
    return im.convert("RGBA")


def press_one(src: Path, dst: Path, colors: int, scale: float, webp: bool, quality: int):
    im = open_rgba(src)
    if scale and scale != 1.0:
        size = (max(1, round(im.width * scale)), max(1, round(im.height * scale)))
        im = im.resize(size, Image.LANCZOS)
    out = im
    if colors:
        out = im.quantize(colors=min(256, colors), method=Image.FASTOCTREE, dither=Image.FLOYDSTEINBERG)
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst, "PNG", optimize=True)
    if webp:
        im.save(dst.with_suffix(".webp"), "WEBP", quality=quality, method=4)
    return src.stat().st_size, dst.stat().st_size


def cmd_press(args) -> int:
    src_dir = Path(args.src)
    dst_dir = Path(args.dst or (src_dir.parent / (src_dir.name + "_pressed")))
    files = sorted(p for p in src_dir.rglob("*") if p.suffix.lower() in SUFFIXES)
    total_in = total_out = 0
    done = 0
    for p in files:
        rel = p.relative_to(src_dir)
        dst = dst_dir / rel.with_suffix(".png")
        if args.dry_run:
            print("would press:", rel)
            continue
        try:
            before, after = press_one(p, dst, args.colors, args.scale, args.webp, args.quality)
        except Exception as exc:  # noqa: BLE001
            print("FAIL", rel, exc)
            continue
        total_in += before
        total_out += after
        done += 1
    if not args.dry_run:
        pct = (100.0 * total_out / total_in) if total_in else 0
        print(f"pressed {done}/{len(files)} -> {dst_dir}")
        print(f"  {total_in/1e6:.1f} MB -> {total_out/1e6:.1f} MB ({pct:.1f}%)")
    return 0


def cmd_split(args) -> int:
    src = Path(args.src)
    dst = Path(args.dst)
    dst.mkdir(parents=True, exist_ok=True)
    im = open_rgba(src)
    rows = max(1, args.rows)
    h = im.height
    part_h = h // rows
    manifest = {"src": src.name, "width": im.width, "height": h, "rows": rows, "parts": []}
    for i in range(rows):
        top = i * part_h
        bottom = h if i == rows - 1 else (i + 1) * part_h
        part = im.crop((0, top, im.width, bottom))
        name = f"part-{i:02d}.png"
        part.save(dst / name, "PNG", optimize=True)
        manifest["parts"].append({"file": name, "top": top, "height": bottom - top})
    (dst / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"split {src.name} -> {rows} parts in {dst}")
    return 0


def cmd_merge(args) -> int:
    src_dir = Path(args.src)
    manifest = json.loads((src_dir / "manifest.json").read_text(encoding="utf-8"))
    canvas = Image.new("RGBA", (manifest["width"], manifest["height"]), (0, 0, 0, 0))
    for part in manifest["parts"]:
        p = src_dir / part["file"]
        if not p.is_file():
            print("missing part:", part["file"])
            return 1
        im = open_rgba(p)
        want = (manifest["width"], part["height"])
        if im.size != want:
            im = im.resize(want, Image.LANCZOS)
        canvas.alpha_composite(im, (0, part["top"]))
    out = Path(args.dst)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, "PNG", optimize=True)
    print(f"merged {len(manifest['parts'])} parts -> {out} {canvas.size}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="本地批量图片压缩 / 大图分片还原")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("press", help="批量压缩")
    p.add_argument("--src", required=True)
    p.add_argument("--dst")
    p.add_argument("--colors", type=int, default=0, help="调色板颜色数；0 = 无损")
    p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--quality", type=int, default=92, help="WebP 质量")
    p.add_argument("--webp", action="store_true")
    p.add_argument("--dry-run", action="store_true")

    s = sub.add_parser("split", help="按行切分大图")
    s.add_argument("--src", required=True)
    s.add_argument("--dst", required=True)
    s.add_argument("--rows", type=int, default=4)

    m = sub.add_parser("merge", help="按清单拼回（尺寸不一致时强制回原尺寸）")
    m.add_argument("--src", required=True)
    m.add_argument("--dst", required=True)

    args = ap.parse_args()
    if args.cmd == "press":
        return cmd_press(args)
    if args.cmd == "split":
        return cmd_split(args)
    return cmd_merge(args)


if __name__ == "__main__":
    sys.exit(main())
