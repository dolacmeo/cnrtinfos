#!/usr/bin/env python3
"""台标状态生成：raw → refine（去背景 / 规范尺寸） → matrix（雪碧图单元）/ x256（方块图）。

用法：
    python scripts/build_logos.py refine                  # raw → refine（去背景 + 规范尺寸）
    python scripts/build_logos.py refine --only 1100001001,3202000002
    python scripts/build_logos.py matrix                  # refine → matrix（512×512 透明单元，用于雪碧图）
    python scripts/build_logos.py x256                    # raw SVG 优先 → x256（256×256 透明底，留边 5px）
    python scripts/build_logos.py verify                  # 校验 refine/matrix/x256 规格
    python scripts/build_logos.py sheet --src images/channels/refine --out /tmp/sheet.png --start 0 --count 35

抠图算法（numpy + scipy）：
    1. 边框 60% 以上已透明 → 原样沿用（多为本来就有 alpha 的图）；
    2. 从边框取**调色板**（最多 8 簇），只有「与调色板接近 且 连到边框」的区域才算背景；
       这样不会像早期版本那样把贴着边缘的白色图案当背景删掉；
    3. 渐变背景用「调色板距离 + 平滑区连通扩展」整块吃掉，避免只删半截；
    4. 闭合孔洞（文字笔画内部）只在「面积 ≤ 0.4% 且 ≥97% 像素贴背景色」时回填，
       避免误删白色文字；
    5. 边缘用 0.6px 高斯羽化 alpha，缓解低分辨率锯齿；
    6. 删除后剩余像素不足 5% 视为误删，回退原图并标记 unsafe。

    人工覆盖：images/channels/refine-overrides.tsv，两列 台号<TAB>模式，模式取值：
    auto（默认） | keep（不处理） | fill（激进填孔洞） | white / black（强制单色背景） | manual（跳过，留给人工）
"""
import argparse
import io
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "images" / "channels" / "raw"
REFINE = ROOT / "images" / "channels" / "refine"
MATRIX = ROOT / "images" / "channels" / "matrix"
X256 = ROOT / "images" / "channels" / "x256"
OVERRIDES = ROOT / "images" / "channels" / "refine-overrides.tsv"
REPORT = ROOT / "images" / "channels" / "refine-report.tsv"
REFINE_MAX = 1024           # 暂定：refine 最长边上限
MATRIX_CANVAS, MATRIX_PAD = 512, 24  # 暂定：雪碧图单元画布与留白
CANVAS, PAD = 256, 10  # 四周留 10px 透明边

TOL = 16            # 调色板距离（背景判定）
RESCUE_D = 48       # 渐变扩展的宽松距离
GRAD_MAX = 10       # 渐变扩展允许的平滑度
HOLE_CAP = 0.004    # 孔洞面积上限（占全图）
HOLE_TIGHT = 8      # 孔洞必须贴合背景色的距离
FILL_CAP = 0.02     # fill 模式的孔洞上限
SAFE_MIN = 0.005    # 剩余像素低于 0.5% 视为误删（正常台标可能只占画布 3%）


def load_overrides() -> dict:
    if not OVERRIDES.exists():
        return {}
    out = {}
    for line in OVERRIDES.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 2:
            out[parts[0].strip()] = parts[1].strip()
    return out


def ring_mask(shape, r=3):
    m = np.zeros(shape, bool)
    m[:r] = m[-r:] = True
    m[:, :r] = m[:, -r:] = True
    return m


def palette(rgb, rm, alpha, k=8):
    px = rgb[rm & (alpha >= 200)]
    if len(px) == 0:
        return np.array([[255, 255, 255]], np.int16)
    q = (px // 32) * 32
    keys, cnt = np.unique(q, axis=0, return_counts=True)
    cols = []
    for i in np.argsort(-cnt)[:k]:
        sel = (q == keys[i]).all(axis=1)
        if sel.sum() >= 0.01 * len(px):
            cols.append(px[sel].mean(axis=0))
    return np.clip(np.round(np.array(cols)), 0, 255).astype(np.int16)


def dist_to(rgb, cols):
    d = np.full(rgb.shape[:2], 255, np.int16)
    for c in cols:
        d = np.minimum(d, np.abs(rgb - c).max(axis=2))
    return d


def refine_array(arr, mode="auto", tol=TOL, rescue=True):
    h, w = arr.shape[:2]
    a16 = arr.astype(np.int16)
    rgb, alpha = a16[..., :3], a16[..., 3]
    rm = ring_mask((h, w))
    if mode == "keep":
        return None, "keep"
    if mode == "auto" and (alpha[rm] < 16).mean() > 0.55:
        return None, "already"
    if mode in ("white", "black"):
        cols = np.array([[255, 255, 255]] if mode == "white" else [[0, 0, 0]], np.int16)
    else:
        cols = palette(rgb, rm, alpha)
    d = dist_to(rgb, cols)
    cand = (d <= tol) & (alpha >= 200)
    lbl, _ = ndimage.label(cand, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
    bl = np.unique(lbl[rm & cand])
    bl = bl[bl > 0]
    bg = np.isin(lbl, bl)
    gray = a16[..., :3].mean(axis=2).astype(np.float32)
    grad = ndimage.sobel(gray, axis=0) ** 2 + ndimage.sobel(gray, axis=1) ** 2
    if rescue:
        bg = ndimage.binary_propagation(bg, mask=((d <= RESCUE_D) & (grad <= GRAD_MAX ** 2))) | bg
    holes = cand & ~bg
    hl, hn = ndimage.label(holes)
    if hn:
        areas = np.bincount(hl.ravel(), minlength=hn + 1)
        tight = np.bincount(hl.ravel(), weights=(d <= HOLE_TIGHT).ravel(), minlength=hn + 1)
        ratio = tight / np.maximum(areas, 1)
        cap = FILL_CAP if mode == "fill" else HOLE_CAP
        keep_lbl = [i for i in range(1, hn + 1) if areas[i] <= cap * h * w and ratio[i] > 0.97]
        if keep_lbl:
            bg = bg | np.isin(hl, keep_lbl)
    if (~bg).sum() < SAFE_MIN * h * w:
        return None, "unsafe"
    af = ndimage.gaussian_filter((~bg).astype(np.float32), 0.6)
    return np.dstack([rgb.astype(np.uint8), np.clip(af * 255, 0, 255).round().astype(np.uint8)]), "cut"


def normalize_refine(im: Image.Image) -> Image.Image:
    """去掉透明边缘，并把最长边压到 REFINE_MAX 以内（不放大）。"""
    im = im.convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    if max(im.size) > REFINE_MAX:
        ratio = REFINE_MAX / max(im.size)
        im = im.resize((max(1, round(im.width * ratio)), max(1, round(im.height * ratio))), Image.LANCZOS)
    return im


def refine_one(src: Path, dst: Path, mode="auto"):
    arr = np.array(Image.open(src).convert("RGBA"))
    if mode in ("auto", "fill"):
        for tol, rescue in ((TOL, True), (12, True), (8, False)):
            res, how = refine_array(arr, mode, tol, rescue)
            if how != "unsafe":
                break
    else:
        res, how = refine_array(arr, mode)
    if mode == "manual":
        return "manual"
    if res is None:
        dst.parent.mkdir(parents=True, exist_ok=True)
        normalize_refine(Image.fromarray(arr)).save(dst, "PNG", optimize=True)
        return how
    dst.parent.mkdir(parents=True, exist_ok=True)
    normalize_refine(Image.fromarray(res)).save(dst, "PNG", optimize=True)
    return how


def load_image(src: Path) -> Image.Image:
    """读取 raw 图片；SVG 用 resvg 渲染成透明 PNG 再参与画布缩放。"""
    if src.suffix.lower() == ".svg":
        try:
            import resvg_py
        except ImportError:  # 只有 raw 里有 SVG 时才需要；PNG 流程与 verify 不依赖它
            raise SystemExit(
                "处理 SVG 需要 resvg-py：pip install -r requirements.txt（其中已含 resvg-py）。\n"
                "缺它时仍可跑 verify / 仅 PNG 的 refine、matrix、x256。"
            )
        data = resvg_py.svg_to_bytes(svg_path=str(src), width=2048, background=None)
        return Image.open(io.BytesIO(data)).convert("RGBA")
    return Image.open(src).convert("RGBA")


def edge_color(im: Image.Image):
    """取原图边缘背景色，用于 5% 留边延展；边缘全透明则返回 None（延展透明）。"""
    w, h = im.size
    px = im.load()
    ring = []
    sx, sy = max(1, w // 16), max(1, h // 16)
    for x in range(0, w, sx):
        ring.append(px[x, 0]); ring.append(px[x, h - 1])
    for y in range(0, h, sy):
        ring.append(px[0, y]); ring.append(px[w - 1, y])
    cols = [(r, g, b) for (r, g, b, a) in ring if a >= 24]
    if not cols:
        return None
    n = len(cols)
    return (sum(c[0] for c in cols) // n, sum(c[1] for c in cols) // n, sum(c[2] for c in cols) // n)


def canvas_one(src: Path, dst: Path, canvas: int, pad: int, background) -> str:
    try:
        im = load_image(src)
    except Exception:
        return "corrupt"
    bbox = im.getbbox()
    if not bbox:
        return "empty"
    content = im.crop(bbox)
    inner = canvas - pad * 2
    ratio = min(inner / content.width, inner / content.height)
    size = (max(1, round(content.width * ratio)), max(1, round(content.height * ratio)))
    content = content.resize(size, Image.LANCZOS)
    if background:
        out = Image.new("RGB", (canvas, canvas), background)
    else:
        out = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    out.paste(content, ((canvas - size[0]) // 2, (canvas - size[1]) // 2), content)
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst, "PNG", optimize=True, compress_level=9)
    out.save(dst.with_suffix(".webp"), "WEBP", quality=92, method=4)
    return "ok"


def matrix_one(src: Path, dst: Path) -> str:
    return canvas_one(src, dst, MATRIX_CANVAS, MATRIX_PAD, None)


def x256_one(src: Path, dst: Path) -> str:
    return canvas_one(src, dst, CANVAS, PAD, None)


def checker(w, h, cell=16):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            s = 235 if ((x // cell + y // cell) % 2 == 0) else 190
            d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(s, s, s))
    return img


def make_sheet(src_dir: Path, out: Path, start: int, count: int, cols=7, cell=200):
    files = sorted(src_dir.glob("*.png"))[start:start + count]
    rows = (len(files) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * cell, rows * cell), (30, 30, 30))
    dr = ImageDraw.Draw(canvas)
    for i, p in enumerate(files):
        x, y = (i % cols) * cell, (i // cols) * cell
        tile = checker(cell - 4, cell - 4)
        im = Image.open(p).convert("RGBA")
        im.thumbnail((cell - 28, cell - 28))
        tile.paste(im, ((cell - 4 - im.width) // 2, (cell - 6 - im.height) // 2), im)
        canvas.paste(tile, (x + 2, y + 2))
        dr.text((x + 4, y + cell - 14), p.stem, fill=(255, 255, 0))
    canvas.save(out)
    print("sheet:", out, f"{len(files)} 张")


def run_refine(only=None, limit=0, skip_existing=False) -> int:
    modes = load_overrides()
    files = sorted(RAW.glob("*.png"))
    if only:
        want = {x.strip() for x in only.split(",")}
        files = [p for p in files if p.stem in want]
    if limit:
        files = files[:limit]
    stats, unsafe, manual = Counter(), [], []
    for p in files:
        mode = modes.get(p.stem, "auto")
        if mode == "manual":
            manual.append(p.stem)
            stats["manual"] += 1
            continue
        if skip_existing and (REFINE / p.name).exists():
            stats["skipped"] += 1
            continue
        how = refine_one(p, REFINE / p.name, mode)
        stats[how] += 1
        if how == "unsafe":
            unsafe.append(p.stem)
    print("refine:", len(files), "张", dict(stats))
    if unsafe:
        print("unsafe（已回退原图，建议人工确认）:", ", ".join(unsafe[:20]))
    if manual:
        print("manual（按覆盖表跳过）:", ", ".join(manual[:20]))
    return 0 if not unsafe else 2


def stage_sources() -> list[tuple[str, Path]]:
    """raw SVG 优先；其次 refine PNG；最后 raw PNG。"""
    raw_svg = {p.stem: p for p in RAW.glob("*.svg")}
    raw_png = {p.stem: p for p in RAW.glob("*.png") if p.stem not in raw_svg}
    refine = {p.stem: p for p in REFINE.glob("*.png")}
    stems = sorted(set(raw_svg) | set(refine) | set(raw_png))
    return [(s, raw_svg.get(s) or refine.get(s) or raw_png[s]) for s in stems]


def run_matrix(only=None, limit=0, skip_existing=False) -> int:
    files = list(stage_sources())
    if only:
        want = {x.strip() for x in only.split(",")}
        files = [(s, p) for s, p in files if s in want]
    if limit:
        files = files[:limit]
    stats = Counter()
    for stem, p in files:
        dst = MATRIX / f"{stem}.png"
        if skip_existing and dst.exists():
            stats["skipped"] += 1
            continue
        stats[matrix_one(p, dst)] += 1
    print("matrix:", len(files), "张", dict(stats))
    return 0


def run_x256(only=None, limit=0, skip_existing=False) -> int:
    files = list(stage_sources())
    if only:
        want = {x.strip() for x in only.split(",")}
        files = [(s, p) for s, p in files if s in want]
    if limit:
        files = files[:limit]
    stats = Counter()
    for stem, p in files:
        dst = X256 / f"{stem}.png"
        if skip_existing and dst.exists():
            stats["skipped"] += 1
            continue
        stats[x256_one(p, dst)] += 1
    print("x256:", len(files), "张", dict(stats))
    return 0


def run_sprite(src_dir: Path = None, cols=16, cell=256) -> int:
    """台标雪碧图：按台号首位分组、每行 16 个，输出 matrix/ 与 index.json。"""
    import json
    src = src_dir or X256
    _ch = json.loads((ROOT / "data" / "channels" / "channels.json").read_text(encoding="utf-8"))
    media = {c["number"]: ("radio" if c.get("mediaType") == "radio" else "tv") for c in _ch["channels"]}
    files = sorted(src.glob("*.png"))
    groups = {}
    for p in files:
        groups.setdefault(media.get(p.stem, "tv") + "-" + p.stem[0], []).append(p)
    index = {"schema": "cnrtinfos/sprite/v1", "cell": cell, "cols": cols, "groups": {}}
    for lead, items in sorted(groups.items()):
        rows = (len(items) + cols - 1) // cols
        sheet = Image.new("RGBA", (cols * cell, rows * cell), (0, 0, 0, 0))
        pos = {}
        for i, p in enumerate(items):
            im = Image.open(p).convert("RGBA")
            if im.size != (cell, cell):
                im = im.resize((cell, cell), Image.LANCZOS)
            x, y = (i % cols) * cell, (i // cols) * cell
            sheet.alpha_composite(im, (x, y))
            pos[p.stem] = {"x": x, "y": y, "w": cell, "h": cell}
        out = MATRIX / ("sprite-" + lead + ".png")
        sheet.save(out, "PNG", optimize=True, compress_level=9)
        sheet.save(out.with_suffix(".webp"), "WEBP", quality=92, method=4)
        index["groups"][lead] = {"file": "images/channels/matrix/" + out.name,
                                 "webp": "images/channels/matrix/" + out.with_suffix(".webp").name,
                                 "cols": cols, "rows": rows, "count": len(items), "tiles": pos}
        print("sprite:", out.name, len(items), "tiles")
    (MATRIX / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


def verify() -> int:
    errors = []
    stems = sorted({p.stem for p in RAW.glob("*.png")} | {p.stem for p in RAW.glob("*.svg")})
    for stem in stems:
        ref = REFINE / f"{stem}.png"
        if ref.exists():
            c = Image.open(ref)
            if c.mode not in ("RGBA", "LA"):
                errors.append(f"{stem}: refine 无 alpha")
            if max(c.size) > REFINE_MAX:
                errors.append(f"{stem}: refine 尺寸 {c.size} 超过 {REFINE_MAX}px")
        fin = MATRIX / f"{stem}.png"
        if fin.exists():
            f = Image.open(fin)
            if f.size != (MATRIX_CANVAS, MATRIX_CANVAS):
                errors.append(f"{stem}: matrix 尺寸 {f.size}")
        x = X256 / f"{stem}.png"
        if x.exists():
            s = Image.open(x).convert("RGBA")
            if s.size != (CANVAS, CANVAS):
                errors.append(f"{stem}: x256 尺寸 {s.size}")
            if s.getpixel((0, 0))[3] != 0:
                errors.append(f"{stem}: x256 非透明底")
    for e in errors[:20]:
        print("ERROR", e)
    print(f"verify: {len(errors)} error(s)")
    return 1 if errors else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["refine", "matrix", "x256", "sprite", "verify", "sheet"])
    ap.add_argument("--only")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--skip-existing", action="store_true")
    ap.add_argument("--src")
    ap.add_argument("--out")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--count", type=int, default=35)
    args = ap.parse_args()
    if args.stage == "refine":
        return run_refine(args.only, args.limit, args.skip_existing)
    if args.stage == "matrix":
        return run_matrix(args.only, args.limit, args.skip_existing)
    if args.stage == "x256":
        return run_x256(args.only, args.limit, args.skip_existing)
    if args.stage == "sprite":
        return run_sprite(Path(args.src) if args.src else None)
    if args.stage == "verify":
        return verify()
    make_sheet(Path(args.src or REFINE), Path(args.out or (ROOT / "images" / "channels" / "sheet.png")),
               args.start, args.count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
