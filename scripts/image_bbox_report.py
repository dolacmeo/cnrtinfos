#!/usr/bin/env python3
"""台标 / 供应商 LOGO 的**有效尺寸**盘点：按内容边界（bbox）判断，而不是按画布宽度。

背景（TODO L2-03 / L2-05）：`scripts/validate.py` 的 `<100px` 门槛量的是 PNG 画布的 IHDR 宽度，
画布宽 ≠ 图形大——图里可能是大量透明 / 纯色留白（画布虚高），也可能整幅铺满（画布≈内容）。
本脚本用 Pillow 把每张图的**内容框**算出来，给出内容宽高、四周留白与留白占比，
据此把「真小」和「只是留白」分开，并统计全库里画布合格但内容不合格的漏报。

用法：
    python scripts/image_bbox_report.py                        # 默认：L2-03 七张 + L2-05 五张 + 全库统计
    python scripts/image_bbox_report.py --only 2106000002,gci   # 只看指定的台号 / 品牌 code
    python scripts/image_bbox_report.py --all                   # 明细表列出全库逐张结果
    python scripts/image_bbox_report.py --crops tmp/bbox       # 另存内容框裁切预览
    python scripts/image_bbox_report.py --md tmp/r.md --tsv tmp/r.tsv

判定阈值（--min-channel / --min-vendor / --pad 可改）：
    content_w <  min            → 真小（内容本身不够，得换源）
    content_w >= min 且留白重    → 留白过多（画布虚高，裁边能救回一部分）
    content_w >= min 且留白少    → 合格

算法（只用 Pillow）：
    1. PNG 有透明像素 → 内容 = alpha ≥ 16 的像素（透明边即留白）；
    2. 全不透明 → 取 2px 边框的众数色当背景（量化到 8 级），边框纯度 ≥60% 才认，
       内容 = 与背景色的**最大通道差** > 24 的像素；
    3. 边框不纯（照片 / 截图型）→ 无法判定留白，内容按整幅画布计并标注；
    4. 内容框 = 内容像素的外接矩形；留白 = 画布减内容框的四边（含 1px 抗锯齿余量）。
"""
import argparse
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "images" / "channels" / "raw"
VENDORS = ROOT / "images" / "vendors"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

# L2-03：validate 按画布宽度报 <100px 的 7 个台号
CHANNELS_SMALL = ["2106000002", "3202000003", "4104000004", "4413001001",
                  "4416001001", "4418001001", "4420001001"]
# L2-05：盘点表里标「偏低」的 4 张 + 另案讨论的 gci
VENDORS_SMALL = ["guangdianhuijia", "inspur", "tianyi", "zhaoneng", "gci"]

ALPHA_MIN = 16      # alpha 超过它才算内容（滤掉羽化 / 抗锯齿）
BG_TOL = 24         # 与背景色的最大通道差超过它算内容
BG_PURITY = 0.60    # 边框纯色占比低于它 → 认为不是纯色底，不判留白


@dataclass
class Box:
    """一张图的内容框与留白统计。"""
    path: str           # 相对仓库根的路径
    kind: str           # channels / vendors
    key: str            # 台号或品牌 code
    canvas: tuple       # 画布 (W, H)
    content: tuple      # 内容框 (x0, y0, x1, y1)
    bg_mode: str        # 透明底 / 纯色底 / 边框不纯
    bg_rgb: tuple       # 纯色底的背景色，其它为 None
    ink_ratio: float    # 内容像素占画布比例
    pad: tuple          # (左, 上, 右, 下) 绝对留白

    @property
    def content_w(self) -> int:
        return self.content[2] - self.content[0]

    @property
    def content_h(self) -> int:
        return self.content[3] - self.content[1]

    def pad_ratio(self) -> float:
        """左右留白合计占画布宽度的比例。"""
        if not self.canvas[0]:
            return 0.0
        return (self.pad[0] + self.pad[2]) / self.canvas[0]


def border_stats(im, ring: int = 2):
    """边框（四条边各 ring px）的背景色与纯度：返回 (bg_rgb, purity, total)。

    先按 16 级量化找边框众数簇，再在容差 BG_TOL 内算加权均值；
    纯度 = 落在容差内的边框像素占全部边框像素的比例。
    """
    w, h = im.size
    strips = [im.crop((0, 0, w, ring)), im.crop((0, h - ring, w, h)),
              im.crop((0, 0, ring, h)), im.crop((w - ring, 0, w, h))]
    counts = Counter()
    for strip in strips:
        colors = strip.getcolors(1 << 20)
        if colors is None:                       # 颜色太多：退化为左上角 1px 采样
            colors = [(1, strip.getpixel((0, 0)))]
        for n, c in colors:
            counts[c] += n
    total = sum(counts.values()) or 1

    buckets = Counter()
    for c, n in counts.items():
        buckets[tuple(v >> 4 for v in c)] += n
    key = buckets.most_common(1)[0][0]
    seed = [(c, n) for c, n in counts.items() if tuple(v >> 4 for v in c) == key]
    seed = [(c, n) for c, n in seed if n > 0]
    seed_n = sum(n for _, n in seed)
    seed_rgb = [round(sum(c[i] * n for c, n in seed) / seed_n) for i in range(3)]

    inner = [(c, n) for c, n in counts.items()
             if max(abs(c[i] - seed_rgb[i]) for i in range(3)) <= BG_TOL]
    inner_n = sum(n for _, n in inner)
    if not inner_n:
        return tuple(seed_rgb), 0.0, total
    bg = tuple(round(sum(c[i] * n for c, n in inner) / inner_n) for i in range(3))
    return bg, inner_n / total, total


def has_alpha(im) -> bool:
    return im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info


def content_mask(im):
    """返回 (mask, bg_mode, bg_rgb)：mask 里 255 = 内容。"""
    rgba = im.convert("RGBA")
    if has_alpha(im):
        alpha = rgba.getchannel("A")
        if alpha.histogram()[0]:                 # 存在全透明像素 → 透明底
            return alpha.point(lambda v: 255 if v >= ALPHA_MIN else 0), "透明底", None

    rgb = rgba.convert("RGB")
    bg, purity, _ = border_stats(rgb)
    if purity < BG_PURITY:
        return Image.new("L", rgb.size, 255), "边框不纯", None

    diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, bg))
    r, g, b = diff.split()
    mx = ImageChops.lighter(ImageChops.lighter(r, g), b)
    return mx.point(lambda v: 255 if v > BG_TOL else 0), "纯色底", bg


def analyse(path: Path, kind: str, key: str) -> Box:
    if path.read_bytes()[:8] != PNG_MAGIC:
        raise ValueError(f"{path} 不是真 PNG")
    with Image.open(path) as im:
        mask, mode, bg = content_mask(im)
        w, h = im.size
        box = mask.getbbox() or (0, 0, 0, 0)
        ink = mask.histogram()[255] / (w * h) if w * h else 0.0
    pad = (box[0], box[1], w - box[2], h - box[3])
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    return Box(rel, kind, key, (w, h), box, mode, bg, ink, pad)


def verdict(b: Box, min_w: int, pad_flag: float) -> str:
    """判定：先看内容够不够，再看是画布本身小还是留白吃掉了宽度。"""
    if b.content_w < min_w:
        if b.canvas[0] < min_w:
            return "真小（画布就不够）"
        return "真小（留白吃掉宽度）"
    if b.pad_ratio() > pad_flag:
        return "留白过多（裁边可救）"
    if b.bg_mode == "边框不纯":
        return "合格（照片型，按整幅计）"
    return "合格"


def percentile(values: list, q: float) -> int:
    if not values:
        return 0
    s = sorted(values)
    return s[min(len(s) - 1, int(round(q * (len(s) - 1))))]


def scan(dirpath: Path, kind: str, keys=None) -> list:
    rows = []
    targets = [p.stem for p in sorted(dirpath.glob("*.png"))] if keys is None else keys
    for key in targets:
        path = dirpath / f"{key}.png"
        if not path.exists():
            print(f"[skip] 缺图 {path.relative_to(ROOT)}", file=sys.stderr)
            continue
        try:
            rows.append(analyse(path, kind, key))
        except (ValueError, OSError) as exc:
            print(f"[skip] {exc}", file=sys.stderr)
    return rows


HEADERS = ["key", "画布", "内容", "留白 左/上/右/下", "左右留白", "内容占比", "底", "判定"]


def table(rows: list, min_w: int, pad_flag: float) -> list:
    out = ["| " + " | ".join(HEADERS) + " |", "|" + "---|" * len(HEADERS)]
    for b in rows:
        out.append("| {} | {}×{} | {}×{} | {} | {:.0%} | {:.0%} | {} | {} |".format(
            b.key, b.canvas[0], b.canvas[1], b.content_w, b.content_h,
            "/".join(str(v) for v in b.pad), b.pad_ratio(), b.ink_ratio,
            b.bg_mode, verdict(b, min_w, pad_flag)))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="按内容边界（bbox）盘点台标 / LOGO 的有效尺寸")
    ap.add_argument("--only", help="只处理这些 key（台号或品牌 code，逗号分隔）")
    ap.add_argument("--all", action="store_true", help="明细表列出全库逐张结果")
    ap.add_argument("--min-channel", type=int, default=100, help="台标内容宽门槛，默认 100")
    ap.add_argument("--min-vendor", type=int, default=400, help="供应商 LOGO 内容宽建议门槛，默认 400")
    ap.add_argument("--pad", type=float, default=0.15, help="左右留白占比超过它算留白过多，默认 0.15")
    ap.add_argument("--crops", help="把内容框裁切的预览写到这个目录")
    ap.add_argument("--md", default="tmp/image-bbox-report.md", help="Markdown 报告输出路径")
    ap.add_argument("--tsv", default="tmp/image-bbox.tsv", help="明细 TSV 输出路径")
    ap.add_argument("--no-corpus", action="store_true", help="不跑全库统计")
    ap.add_argument("--dir", action="append", metavar="PATH",
                    help="额外盘点某个目录下的 PNG（可重复；用来审候选图）")
    args = ap.parse_args()

    only = [s.strip() for s in args.only.split(",")] if args.only else None
    chan_keys = [k for k in (only or CHANNELS_SMALL) if (RAW / f"{k}.png").exists()]
    vend_keys = [k for k in (only or VENDORS_SMALL) if (VENDORS / f"{k}.png").exists()]
    chan_rows = scan(RAW, "channels", chan_keys)
    vend_rows = scan(VENDORS, "vendors", vend_keys)

    md = ["# 台标 / LOGO 有效尺寸盘点（按内容边界）", "",
          "内容框 = 透明或纯色留白裁掉后的非空像素外接框；「左右留白」= (左+右)/画布宽。", "",
          "判定门槛：台标内容宽 ≥ {}px、供应商 LOGO 内容宽 ≥ {}px、左右留白 ≤ {:.0%}。".format(
              args.min_channel, args.min_vendor, args.pad), "",
          "## L2-03 台标（validate 按画布宽报 <100px 的 7 张）", ""]
    md += table(chan_rows, args.min_channel, args.pad)
    md += ["", "## L2-05 供应商 LOGO（盘点表标「偏低」的 4 张 + gci）", ""]
    md += table(vend_rows, args.min_vendor, args.pad)

    rows = chan_rows + vend_rows
    extra_rows = []
    for d in args.dir or []:
        dirpath = ROOT / d if not Path(d).is_absolute() else Path(d)
        for p in sorted(dirpath.glob("*.png")):
            try:
                extra_rows.append(analyse(p, "extras", p.name))
            except (ValueError, OSError) as exc:
                print(f"[skip] {exc}", file=sys.stderr)
    if extra_rows:
        md += ["", "## 额外目录（{}）".format(", ".join(args.dir)), ""]
        md += table(extra_rows, args.min_channel, args.pad)
        rows += extra_rows
    if not args.no_corpus:
        all_chan = scan(RAW, "channels")
        all_vend = scan(VENDORS, "vendors")
        rows = all_chan + all_vend + extra_rows
        cw = [b.canvas[0] for b in all_chan]
        ccw = [b.content_w for b in all_chan]
        vcw = [b.canvas[0] for b in all_vend]
        vccw = [b.content_w for b in all_vend]
        small_canvas = [b for b in all_chan if b.canvas[0] < args.min_channel]
        small_content = [b for b in all_chan if b.content_w < args.min_channel]
        missed = [b for b in all_chan if b.canvas[0] >= args.min_channel
                  and b.content_w < args.min_channel]
        padded = [b for b in all_chan if b.pad_ratio() > 0.30]
        miss_v = [b for b in all_vend if b.canvas[0] >= args.min_vendor
                  and b.content_w < args.min_vendor]
        md += ["", "## 全库统计", "",
               "| 项 | 台标（{} 张） | 供应商（{} 张） |".format(len(all_chan), len(all_vend)),
               "|---|---|---|",
               "| 画布宽 中位 / 最小 / 最大 | {} / {} / {} | {} / {} / {} |".format(
                   percentile(cw, .5), min(cw), max(cw),
                   percentile(vcw, .5), min(vcw), max(vcw)),
               "| 内容宽 中位 / 最小 / 最大 | {} / {} / {} | {} / {} / {} |".format(
                   percentile(ccw, .5), min(ccw), max(ccw),
                   percentile(vccw, .5), min(vccw), max(vccw)),
               "| 内容宽 P10 / P25 / P75 | {} / {} / {} | {} / {} / {} |".format(
                   percentile(ccw, .1), percentile(ccw, .25), percentile(ccw, .75),
                   percentile(vccw, .1), percentile(vccw, .25), percentile(vccw, .75)),
               "| 画布 < {}px（validate 会报 WARN） | {} | {} |".format(
                   args.min_channel, len(small_canvas),
                   sum(1 for b in all_vend if b.canvas[0] < args.min_vendor)),
               "| 内容宽 < {}px（真实偏小） | {} | {} |".format(
                   args.min_channel, len(small_content),
                   sum(1 for b in all_vend if b.content_w < args.min_vendor)),
               "| 画布 ≥ {}px 但内容 < {}px（画布口径漏报） | {} | {} |".format(
                   args.min_channel, args.min_channel, len(missed), len(miss_v)),
               "| 左右留白 > 30%（画布虚高） | {} | {} |".format(
                   len(padded), sum(1 for b in all_vend if b.pad_ratio() > 0.30)),
               ""]
        if missed:
            md += ["### 画布合格但内容 <{}px 的台标（内容宽升序，前 25 张）".format(
                args.min_channel), "",
                "| 台号 | 画布 | 内容宽 | 左右留白 |", "|---|---|---|---|"]
            for b in sorted(missed, key=lambda x: x.content_w)[:25]:
                md.append("| {} | {}×{} | {} | {:.0%} |".format(
                    b.key, b.canvas[0], b.canvas[1], b.content_w, b.pad_ratio()))
            md.append("")
        if args.all:
            md += ["", "## 全库明细（台标）", ""]
            md += table(all_chan, args.min_channel, args.pad)
            md += ["", "## 全库明细（供应商）", ""]
            md += table(all_vend, args.min_vendor, args.pad)

    if args.crops:
        outdir = ROOT / args.crops
        outdir.mkdir(parents=True, exist_ok=True)
        for b in rows:
            if b.content_w > 0 and b.content_h > 0:
                with Image.open(ROOT / b.path) as im:
                    im.convert("RGBA").crop(b.content).save(outdir / (b.key + ".png"))
        print("内容框预览写到 {}".format(outdir.relative_to(ROOT)))

    (ROOT / args.md).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / args.md).write_text("\n".join(md) + "\n", encoding="utf-8")
    with (ROOT / args.tsv).open("w", encoding="utf-8", newline="") as fh:
        fh.write("key\tkind\tcanvasW\tcanvasH\tcontentW\tcontentH\tpadL\tpadT\tpadR\tpadB\t"
                 "padRatio\tinkRatio\tbg\tverdict\tpath\n")
        for b in rows:
            mm = args.min_channel if b.kind == "channels" else args.min_vendor
            cells = ([b.key, b.kind, str(b.canvas[0]), str(b.canvas[1]),
                      str(b.content_w), str(b.content_h)] + [str(v) for v in b.pad] +
                     ["{:.3f}".format(b.pad_ratio()), "{:.3f}".format(b.ink_ratio),
                      b.bg_mode, verdict(b, mm, args.pad), b.path])
            fh.write("\t".join(cells) + "\n")

    for b in chan_rows + vend_rows:
        mm = args.min_channel if b.kind == "channels" else args.min_vendor
        print("{:<16} 画布 {:<7} 内容 {:<7} 留白 {:>3}/{:<3}/{:<3}/{:<3} {}".format(
            b.key, "{}×{}".format(*b.canvas), "{}×{}".format(b.content_w, b.content_h),
            *b.pad, verdict(b, mm, args.pad)))
    print("\n报告 {} / 明细 {}".format(args.md, args.tsv))
    return 0


if __name__ == "__main__":
    sys.exit(main())
