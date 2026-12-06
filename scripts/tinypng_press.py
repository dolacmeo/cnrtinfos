#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 TinyPNG（api.tinify.com）批量压缩 PNG，绕开它的两个限制：

    限制 1：一批最多 20 张      -> --batch 20 分批提交，逐批汇总
    限制 2：单张最多 5 MB       -> 超过 5 MB 的图按行切分，分片上传，
                                   下载后按原始像素拼回（尺寸严格还原）

准备：
    1) 注册 tinypng.com 开发者账号，拿 API key（免费额度 500 张/月）；
    2) export TINIFY_KEY=xxxx  或 --key xxxx。

用法：
    python scripts/tinypng_press.py --src images/channels/x256 --dst out --dry-run
    python scripts/tinypng_press.py --src images/channels/matrix --dst out
    python scripts/tinypng_press.py --src a.png b.png --dst out --batch 20 --webp

说明：
    - 只处理 PNG；输出保持原文件名；
    - 已存在的输出会跳过（可续跑）；
    - 每张压缩结果会记录在 <dst>/.tinypng-log.json；
    - 分片策略：按行对半切，某片仍 >5MB 就继续递归切，直到每片都 <5MB；
    - 拼回时若服务返回的尺寸与分片不一致，强制缩放回原尺寸。
"""
import argparse
import base64
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

LIMIT_BYTES = 5 * 1024 * 1024
API = "https://api.tinify.com/shrink"
UA = "cnrtinfos-tinypng/1.0"


def png_bytes(im: Image.Image) -> bytes:
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def shrink_bytes(data: bytes, key: str) -> bytes:
    """上传一张（≤5MB）PNG，返回压缩后的字节。"""
    auth = "Basic " + base64.b64encode(("api:" + key).encode()).decode()
    req = urllib.request.Request(API, data=data, method="POST")
    req.add_header("Authorization", auth)
    req.add_header("Content-Type", "image/png")
    req.add_header("User-Agent", UA)
    with urllib.request.urlopen(req, timeout=120) as resp:
        out_url = resp.headers.get("Location") or ""
        body = resp.read()
        if not out_url:
            try:
                out_url = json.loads(body)["output"]["url"]
            except Exception:  # noqa: BLE001
                raise RuntimeError("TinyPNG 没有返回输出地址")
    req2 = urllib.request.Request(out_url)
    req2.add_header("Authorization", auth)
    req2.add_header("User-Agent", UA)
    with urllib.request.urlopen(req2, timeout=120) as resp2:
        return resp2.read()


def split_recursive(im: Image.Image, box, limit, depth=0):
    """把 box 区域切成若干片，保证每片编码后 < limit。返回 [(box, bytes)]。"""
    if box is None:
        box = (0, 0, im.width, im.height)
    part = im.crop(box)
    data = png_bytes(part)
    if len(data) <= limit or depth > 6 or part.height <= 8:
        return [(box, data)]
    top, bottom = box[1], box[3]
    mid = (top + bottom) // 2
    out = []
    out += split_recursive(im, (box[0], top, box[2], mid), limit, depth + 1)
    out += split_recursive(im, (box[0], mid, box[2], bottom), limit, depth + 1)
    return out


def compress_file(src: Path, dst: Path, key: str, limit: int):
    """压缩单张：≤limit 直接传，>limit 切分后传再拼回。返回 (in_bytes, out_bytes, parts)。"""
    before = src.stat().st_size
    im = Image.open(src).convert("RGBA")
    if before <= limit:
        out = shrink_bytes(png_bytes(im), key)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(out)
        return before, dst.stat().st_size, 1
    pieces = split_recursive(im, None, limit)
    canvas = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for box, data in pieces:
        out = shrink_bytes(data, key)
        piece = Image.open(io.BytesIO(out)).convert("RGBA")
        want = (box[2] - box[0], box[3] - box[1])
        if piece.size != want:
            piece = piece.resize(want, Image.LANCZOS)
        canvas.alpha_composite(piece, (box[0], box[1]))
    dst.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst, "PNG", optimize=True)
    return before, dst.stat().st_size, len(pieces)


def collect(srcs):
    files = []
    for s in srcs:
        p = Path(s)
        if p.is_dir():
            files += sorted(x for x in p.rglob("*.png") if x.is_file())
        elif p.is_file() and p.suffix.lower() == ".png":
            files.append(p)
    return files


def main() -> int:
    ap = argparse.ArgumentParser(description="TinyPNG 批量压缩（20/批、5MB 上限自动切分还原）")
    ap.add_argument("--src", nargs="+", required=True, help="目录或文件")
    ap.add_argument("--dst", required=True, help="输出目录")
    ap.add_argument("--key", default=os.environ.get("TINIFY_KEY", ""))
    ap.add_argument("--batch", type=int, default=20, help="每批最多张数（TinyPNG 限制 20）")
    ap.add_argument("--limit-mb", type=float, default=5.0)
    ap.add_argument("--webp", action="store_true", help="额外产出 webp")
    ap.add_argument("--dry-run", action="store_true", help="只打印计划，不联网")
    ap.add_argument("--base", help="输出相对 src 的根（默认每个源目录自身）")
    args = ap.parse_args()

    limit = int(args.limit_mb * 1024 * 1024)
    files = collect(args.src)
    if not files:
        print("没有找到 PNG")
        return 1

    # 计划
    plan = []
    for p in files:
        size = p.stat().st_size
        parts = 1
        if size > limit:
            im = Image.open(p).convert("RGBA")
            parts = len(split_recursive(im, None, limit))
        plan.append((p, size, parts))

    over = [x for x in plan if x[1] > limit]
    print(f"待处理 {len(plan)} 张 | 超过 {args.limit_mb:g}MB 需切分 {len(over)} 张 | 预计上传 {sum(x[2] for x in plan)} 片")
    for p, size, parts in over:
        print(f"  split {p.name} {size/1e6:.1f}MB -> {parts} 片")

    if args.dry_run:
        batches = (len(plan) + args.batch - 1) // args.batch
        print(f"分批：{batches} 批（每批 ≤{args.batch} 张）")
        return 0
    if not args.key:
        print("缺少 API key：export TINIFY_KEY=... 或 --key", file=sys.stderr)
        return 2

    log_path = Path(args.dst) / ".tinypng-log.json"
    done = {}
    if log_path.exists():
        try:
            done = json.loads(log_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            done = {}

    total_in = total_out = 0
    failures = []
    batch_no = 0
    for i in range(0, len(plan), args.batch):
        batch_no += 1
        chunk = plan[i:i + args.batch]
        print(f"== 批次 {batch_no}/{(len(plan) + args.batch - 1)//args.batch}（{len(chunk)} 张）")
        for p, _size, _parts in chunk:
            try:
                src_root = next((s for s in args.src if p.is_relative_to(Path(s))), p.parent)
                rel = p.relative_to(Path(src_root) if Path(src_root).is_dir() else p.parent)
                dst = Path(args.dst) / rel
                if dst.exists():
                    print("  skip", rel)
                    continue
                before, after, parts = compress_file(p, dst, args.key, limit)
                total_in += before
                total_out += after
                done[str(rel)] = {"in": before, "out": after, "parts": parts}
                print(f"  {rel}: {before/1e6:.2f}MB -> {after/1e6:.2f}MB ({parts} 片)")
                if args.webp:
                    Image.open(dst).convert("RGBA").save(dst.with_suffix(".webp"), "WEBP", quality=92, method=4)
            except urllib.error.HTTPError as exc:
                failures.append((str(p), f"HTTP {exc.code}"))
                print("  FAIL", p.name, exc.code)
            except Exception as exc:  # noqa: BLE001
                failures.append((str(p), str(exc)[:120]))
                print("  FAIL", p.name, str(exc)[:120])
            time.sleep(0.1)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(json.dumps(done, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    pct = (100.0 * total_out / total_in) if total_in else 0
    print(f"完成：{total_in/1e6:.1f} MB -> {total_out/1e6:.1f} MB ({pct:.1f}%)，失败 {len(failures)}")
    for f in failures[:10]:
        print("  ", f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
