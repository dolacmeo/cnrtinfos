#!/usr/bin/env python3
"""CNRTINFOS 校验：schema、台号/ID 契约、分类与台号段、台标文件。CI 与本地提交前都跑这个。

退出码：0 = 通过；1 = 有 ERROR（WARN 只提示，不阻塞）。

检查项（ERROR）：
    - 任何文件不得出现 m3u8/flv/ts 流地址；
    - dist 必须通过 dist/schema.json 的 JSON Schema 校验；
    - dist/devices.json 与 dist/websites.json 必须通过 schema.json 的
      definitions.devices / definitions.websites 校验，且图标引用存在；
    - 台号 10 位（中央 / 大陆 / 港澳台），全局唯一；
      前 6 位区划合法且与号段一致（号段 ↔ 区划），第 7 位类型位与 mediaType 一致；
    - id 为域名式小写串且全局唯一；
    - category 必须在枚举内，且与台号编号段一致（800 购物 / 900 付费，仅中央 / 大陆块）；
    - category 必须在枚举内，且与台号编号段一致（800 购物 / 900 付费，仅中央 / 大陆块；
      带 refs.iptv 的境内 IPTV 名录频道不受号段约束，三位编号全部可用）；
    - level 与区划码层级一致；region.gb 与台号前 6 位一致；
    - logos.raw 指向的文件必须存在且是真 PNG；
    - data/websites/websites.json 的字段、id/domain 唯一性与图标引用；
    - channels.min.json 与全量一致。

检查项（WARN）：
    - 台标宽度 < 100px、内容重复、未被引用的多余 PNG；
      （内容重复：已登记在 data/channels/logo-shared.tsv 的共用组除外）；
    - 台标来源清单缺失 URL。

仅产物模式：目录里没有 `data/` 时（下游只嵌入 dist/ + images/ + scripts/），
自动跳过与真源的一致性检查（快照、沿革、设备 / 网站真源），只校验产物自身；
并核对最小嵌入清单里的 images/channels/x256 与雪碧图文件是否齐备。
CI 与仓库内运行时 `data/` 都在，行为不变。
"""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
DATA = ROOT / "data"
SHARED = DATA / "channels" / "logo-shared.tsv"
FULL = DIST / "cnrtinfos.json"
MIN = DIST / "channels.min.json"
SCHEMA = DIST / "schema.json"
LOGO_DIR = ROOT / "images" / "channels" / "raw"
X256 = ROOT / "images" / "channels" / "x256"
MATRIX = ROOT / "images" / "channels" / "matrix"
BOXES = ROOT / "data" / "devices" / "brands.json"
BOXES_MODELS = ROOT / "data" / "devices" / "models.json"
WEBSITES = ROOT / "data" / "websites" / "websites.json"
PUB_DEVICES = DIST / "devices.json"
PUB_WEBSITES = DIST / "websites.json"
HISTORY = ROOT / "data" / "channels" / "history.json"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MIN_WIDTH = 100
STREAM_PAT = re.compile(r"https?://[^\s\x22\x27]+\.(m3u8|flv|ts)(?=[\x22\x27\s?]|$)", re.I)
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.[a-z]{2,5}$")
TV_CATEGORIES = {"general", "news", "sports", "movie", "kids", "education", "business",
                 "science", "culture", "agriculture", "shopping", "paid", "other"}
RADIO_CATEGORIES = {"general", "news", "traffic", "music", "business", "culture", "life",
                    "agriculture", "education", "sports", "elder", "ethnic", "paid", "other"}
SKIP_SUFFIX = {".png", ".jpg", ".jpeg", ".webp", ".ico", ".zip", ".svg"}

# 港澳台区划：只认三个 GB/T 2260 省级码（docs/id-spec.md §一.4.1）
HMT_REGIONS = ("710000", "810000", "820000")

errors: list[str] = []
warnings: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_no_streams() -> None:
    tmp = ROOT / "tmp"   # 采集缓存与一次性草稿（.gitignore 排除，不入库），不参与红线扫描
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts or "__pycache__" in path.parts or tmp in path.parents:
            continue
        if path.suffix.lower() in SKIP_SUFFIX:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if STREAM_PAT.search(text):
            err(f"{path.relative_to(ROOT)}: 出现流地址（禁止）")


def check_schema(doc: dict) -> None:
    schema = load(SCHEMA)
    try:
        import jsonschema
    except ModuleNotFoundError:
        warn("未安装 jsonschema，跳过 schema 校验（CI 会装）")
        return
    try:
        jsonschema.validate(doc, schema)
    except jsonschema.ValidationError as e:
        where = "/".join(str(p) for p in e.absolute_path) or "(root)"
        err(f"schema 校验失败 @ {where}: {e.message}")


def check_published(name: str, schema_key: str) -> None:
    """校验 dist/devices.json / dist/websites.json 与 schema.json 的 definitions 段。"""
    path = DIST / name
    if not path.exists():
        err(f"缺少 dist/{name}，先跑 python scripts/build.py")
        return
    try:
        doc = load(path)
    except json.JSONDecodeError as exc:
        err(f"dist/{name} 不是合法 JSON: {exc}")
        return
    schema = load(SCHEMA).get("definitions", {}).get(schema_key)
    if schema is None:
        err(f"dist/schema.json 缺少 definitions.{schema_key}")
        return
    try:
        import jsonschema
    except ModuleNotFoundError:
        warn("未安装 jsonschema，跳过 dist/%s 校验（CI 会装）" % name)
        return
    try:
        jsonschema.validate(doc, schema)
    except jsonschema.ValidationError as e:
        where = "/".join(str(p) for p in e.absolute_path) or "(root)"
        err(f"dist/{name} schema 校验失败 @ {where}: {e.message}")


def check_published_devices() -> None:
    """dist/devices.json：品牌 / 型号引用、LOGO 与机型图片路径。"""
    check_published("devices.json", "devices")
    if not PUB_DEVICES.exists():
        return
    try:
        doc = load(PUB_DEVICES)
    except json.JSONDecodeError:
        return
    brands = doc.get("brands") or []
    codes = [b.get("code") for b in brands]
    if len(codes) != len(set(codes)):
        err("dist/devices.json: brand code 重复")
    code_set = set(codes)
    for b in brands:
        logo = b.get("logo")
        if logo and not (ROOT / logo).is_file():
            err(f"dist/devices.json: 品牌 LOGO 不存在 {logo}")
    models = doc.get("models") or []
    if len({m.get("id") for m in models}) != len(models):
        err("dist/devices.json: model id 重复")
    for m in models:
        if m.get("brand") not in code_set:
            err(f"dist/devices.json: model {m.get('id')} 的 brand 无效")
    stats = doc.get("stats") or {}
    if stats.get("brands") != len(brands) or stats.get("models") != len(models):
        err("dist/devices.json: stats.brands / stats.models 与条目数不一致")
    detail = doc.get("detail") or {}
    if detail.get("schema") != "cnrtinfos/devices/models/v1":
        err(f"dist/devices.json: detail.schema 标识错误 {detail.get('schema')!r}")
    detail_brands = detail.get("brands") or []
    detail_models = detail.get("models") or []
    detail_codes = {b.get("code") for b in detail_brands}
    if len({m.get("id") for m in detail_models}) != len(detail_models):
        err("dist/devices.json: detail model id 重复")
    for m in detail_models:
        if m.get("brand") not in detail_codes:
            err(f"dist/devices.json: detail model {m.get('id')} 的 brand 无效")
        for img in m.get("images") or []:
            path = img.get("path")
            if path and not (ROOT / path).is_file():
                err(f"dist/devices.json: detail model {m.get('id')} 的图片不存在 {path}")
    detail_stats = detail.get("stats") or {}
    if detail_stats.get("models") != len(detail_models):
        err("dist/devices.json: detail.stats.models 与机型数不一致")


def check_published_websites() -> None:
    """dist/websites.json：站点唯一性、图标引用与 stats。"""
    check_published("websites.json", "websites")
    if not PUB_WEBSITES.exists():
        return
    try:
        doc = load(PUB_WEBSITES)
    except json.JSONDecodeError:
        return
    sites = doc.get("sites") or []
    ids = [s.get("id") for s in sites]
    domains = [s.get("domain") for s in sites]
    if len(ids) != len(set(ids)):
        err("dist/websites.json: id 重复")
    if len(domains) != len(set(domains)):
        err("dist/websites.json: domain 重复")
    for s in sites:
        logo = s.get("logo")
        if not logo:
            err(f"dist/websites.json: {s.get('id')} 缺 logo")
            continue
        path = ROOT / logo
        if not path.is_file():
            err(f"dist/websites.json: {s.get('id')} 的图标不存在 {logo}")
        elif path.suffix.lower() not in (".png", ".svg"):
            err(f"dist/websites.json: {s.get('id')} 图标格式不合法 {logo}")
    stats = doc.get("stats") or {}
    if stats.get("sites") != len(sites):
        err("dist/websites.json: stats.sites 与站点数不一致")
    if WEBSITES.exists():
        source = load(WEBSITES).get("sites") or []
        if len(source) != len(sites):
            err("dist/websites.json 与 data/websites/websites.json 站点数不一致")


def has_jsonschema() -> bool:
    try:
        import jsonschema  # noqa: F401
        return True
    except ModuleNotFoundError:
        return False


def check_media_assets() -> None:
    """仅产物模式：核对最小嵌入清单里的 x256 图与雪碧图文件存在。"""
    if not X256.is_dir():
        warn("缺少 images/channels/x256/（最小嵌入清单要求）")
    if not MATRIX.is_dir():
        warn("缺少 images/channels/matrix/（最小嵌入清单要求）")
    elif not (MATRIX / "index.json").is_file():
        warn("缺少 images/channels/matrix/index.json（雪碧图坐标索引）")
    for name in ("logos-tv.json", "logos-radio.json"):
        path = DIST / name
        if not path.is_file():
            err(f"缺少 dist/{name}")
            continue
        doc = load(path)
        for number, item in (doc.get("logos") or {}).items():
            if X256.is_dir():
                rel = item.get("x256")
                if rel and not (ROOT / rel).is_file():
                    err(f"{name} {number}: x256 文件缺失 {rel}")
            if MATRIX.is_dir():
                sprite = item.get("sprite") or {}
                group = ((doc.get("sprite") or {}).get("groups") or {}).get(sprite.get("group"))
                if group:
                    for key in ("file", "webp"):
                        rel = group.get(key)
                        if rel and not (ROOT / rel).is_file():
                            err(f"{name} 分组 {sprite.get('group')}: 缺少 {rel}")


def level_of(gb: str) -> str:
    if gb == "000000":
        return "central"
    if gb[2:] == "0000":
        return "province"
    if gb[4:] == "00":
        return "city"
    return "county"


def block_of(number: str) -> str:
    """按 docs/id-spec.md §一.6 解析台号号段；非法返回 invalid。"""
    if not re.fullmatch(r"[0-9]{10}", number or ""):
        return "invalid"
    head = number[0]
    if head == "0":                             # 0 开头只有 000000
        return "central" if number[:6] == "000000" else "invalid"
    if head in "123456":
        return "domestic"
    if number[:6] in HMT_REGIONS:
        return "hmt"
    return "invalid"


def block_of_region(gb: str) -> str:
    """区划码应属的号段；港澳台只认三个省级码。"""
    if gb == "000000":
        return "central"
    if gb in HMT_REGIONS:
        return "hmt"
    if gb[0] in "123456":
        return "domestic"
    return "invalid"


def check_channels(doc: dict) -> None:
    seen_numbers: set[str] = set()
    seen_ids: set[str] = set()
    no_logo = 0
    for ch in doc.get("channels", []):
        label = ch.get("name") or ch.get("id") or "?"
        num = ch.get("number", "")
        block = block_of(num)
        if block == "invalid":
            err(f"台号格式错误（应为 10 位）: {label} -> {num!r}")
            continue
        if num in seen_numbers:
            err(f"台号重复: {num} ({label})")
        seen_numbers.add(num)

        cid = ch.get("id", "")
        if not ID_RE.match(cid):
            err(f"id 不合规（应为域名式小写串）: {label} -> {cid!r}")
        if cid in seen_ids:
            err(f"id 重复: {cid} ({label})")
        seen_ids.add(cid)

        gb = (ch.get("region") or {}).get("gb", "")
        if not re.fullmatch(r"\d{6}", gb or ""):
            err(f"区划码错误: {num} -> {gb!r}")
        else:
            want = block_of_region(gb)
            if want == "invalid":
                err(f"区划码不在任何号段内（0 开头只有 000000；7 / 8 只认 "
                    f"{' / '.join(HMT_REGIONS)}）: {label} gb={gb}")
            else:
                if gb != num[:6]:
                    err(f"区划码与台号不一致: {num} vs {gb} ({label})")
                elif want != block:
                    err(f"号段与区划不一致: {label} num={num} 属 {block} 段，"
                        f"gb={gb} 属 {want} 段")
                if level_of(gb) != ch.get("level"):
                    err(f"level 与区划层级不一致: {label} gb={gb} level={ch.get('level')}")

        want_type = "0" if ch.get("mediaType") == "tv" else "1"
        if num[6] != want_type:
            err(f"类型位与 mediaType 不一致: {label} num={num} mediaType={ch.get('mediaType')}")

        cat = ch.get("category")
        cats = RADIO_CATEGORIES if ch.get("mediaType") == "radio" else TV_CATEGORIES
        if cat not in cats:
            err(f"category 不在 {ch.get('mediaType')} 的枚举内: {label} -> {cat!r}")
        # 800 / 900 段只适用于中央与大陆块；港澳台不设段（§一.4.4）
        # 境内 IPTV 与专有频道名录（refs.iptv）三位编号 001-999 全部可用，
        # 不受 800 / 900 号段约束（docs/decisions.md §11，2026-12-24 维护者决定）。
        if block in ("central", "domestic") and not (ch.get("refs") or {}).get("iptv"):
            seq = int(num[7:])
            if 800 <= seq <= 899:
                if cat != "shopping":
                    err(f"800 段应为 shopping: {label} num={num} category={cat}")
            elif 900 <= seq <= 999:
                if cat not in ("paid", "shopping"):
                    err(f"900 段应为 paid/shopping: {label} num={num} category={cat}")
            elif cat in ("shopping", "paid"):
                err(f"普通段不应出现 {cat}: {label} num={num}")

        # group 是港澳台记录的排序单位（同组连续），schema 里为可选字段（§一.8）
        group = ch.get("group")
        if group is not None and (not isinstance(group, str) or not group.strip()):
            err(f"group 必须是非空字符串: {label} -> {group!r}")
        elif block == "hmt" and not group:
            warn(f"港澳台频道缺 group（组名，用于同组连续排序）: {label} ({num})")

        # 港澳台名称用当地繁体；项目同时保留简体字段（nameHans / groupHans）
        for key in ("nameHans", "groupHans"):
            value = ch.get(key)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                err(f"{key} 必须是非空字符串: {label} -> {value!r}")
            elif block == "hmt" and not value:
                err(f"港澳台频道缺 {key}: {label} ({num})")

        # dist 不存台标路径：按「images/channels/raw/<台号>.png」约定直接检查文件
        # （raw 里 SVG 优先于 PNG，两种都算有台标）
        if not (LOGO_DIR / f"{num}.png").exists() and not (LOGO_DIR / f"{num}.svg").exists():
            no_logo += 1
    if no_logo:
        warnings.append(f"{no_logo} 个频道暂无台标")


def check_frequencies(doc: dict) -> None:
    band_units = {"FM": "MHz", "DAB": "MHz", "AM": "kHz", "MW": "kHz", "SW": "kHz"}
    for ch in doc.get("channels", []):
        label = ch.get("name") or ch.get("id") or "?"
        freqs = ch.get("frequencies")
        if freqs is None:
            continue
        if not isinstance(freqs, list):
            err(f"frequencies 不是数组: {label}")
            continue
        if ch.get("mediaType") != "radio" and freqs:
            err(f"非广播频道不应有 frequencies: {label}")
        seen: set[tuple] = set()
        for f in freqs:
            if not isinstance(f, dict):
                err(f"frequencies 项不是对象: {label}")
                continue
            band, value, unit = f.get("band"), f.get("value"), f.get("unit")
            city = f.get("city") or ""
            if band not in band_units:
                err(f"frequencies band 非法: {label} -> {band!r}")
            elif not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
                err(f"frequencies value 非正数: {label} -> {value!r}")
            elif unit != band_units[band]:
                err(f"frequencies unit 与 band 不匹配: {label} {band} {unit!r}")
            key = (band, value, city)
            if key in seen:
                err(f"frequencies 重复: {label} {band} {value} {city}")
            seen.add(key)
        refs = ch.get("refs") or {}
        sources = refs.get("frequencySources")
        if freqs:
            if not isinstance(sources, list) or not sources:
                err(f"有频率但缺少 refs.frequencySources: {label}")
            else:
                for url in sources:
                    if not isinstance(url, str) or not url.startswith(("http://", "https://")):
                        err(f"refs.frequencySources 含非法 URL: {label} -> {url!r}")
        elif sources:
            err(f"无频率但存在 refs.frequencySources: {label}")


def check_min(doc: dict) -> None:
    if not MIN.exists():
        err("缺少 dist/channels.min.json")
        return
    mn = load(MIN)
    if mn.get("count") != len(doc.get("channels", [])):
        err(f"channels.min.json count={mn.get('count')} 与全量 {len(doc.get('channels', []))} 不一致")
    if len(mn.get("channels", [])) != mn.get("count"):
        err("channels.min.json 的 channels 长度与 count 不一致")


def check_refs(doc: dict) -> None:
    source_ids = {s.get("id") for s in doc.get("sources", [])}
    for ch in doc.get("channels", []):
        refs = ch.get("refs") or {}
        snap = refs.get("nrta")
        if snap:
            if not (ROOT / "data" / "cnnrta" / f"{snap}.json").exists():
                err(f"refs.nrta 指向不存在的快照: {ch.get('id')} -> {snap}")
            if f"nrta-{snap}" not in source_ids:
                err(f"refs.nrta 未登记进 sources: {ch.get('id')} -> nrta-{snap}")
        lic = refs.get("nrtaLicense")
        if lic and ch.get("license") and lic != ch["license"]:
            err(f"refs.nrtaLicense 与 license 不一致: {ch.get('id')} {lic} vs {ch['license']}")


def load_shared() -> dict[str, int]:
    """共用台标清单 data/channels/logo-shared.tsv：台号 → 组序号。仅产物模式下没有这个文件。"""
    groups: dict[str, int] = {}
    if not SHARED.exists():
        return groups
    for i, line in enumerate(SHARED.read_text(encoding="utf-8").splitlines()[1:], 1):
        if not line.strip() or line.startswith("#"):
            continue
        for num in line.split("\t", 1)[0].split(","):
            num = num.strip()
            if num:
                groups[num] = i
    return groups


def check_logos(doc: dict) -> None:
    """台标文件与 channels[].refs.logoSource 的一致性（不再有独立 sources.json）。"""
    channels = doc.get("channels", [])
    paths = sorted(LOGO_DIR.glob("*.png")) + sorted(LOGO_DIR.glob("*.svg"))
    present = {p.stem for p in paths}
    digests: dict[str, str] = {}
    shared = load_shared()
    hit_groups: set[int] = set()
    for path in paths:
        data = path.read_bytes()
        if path.suffix.lower() == ".png":
            if data[:8] != PNG_MAGIC:
                err(f"{path.name}: 不是真 PNG")
                continue
            width = struct.unpack(">II", data[16:24])[0]
            if width < MIN_WIDTH:
                warn(f"{path.name}: 宽度 {width}px < {MIN_WIDTH}px")
        else:
            if b"<svg" not in data[:512]:
                err(f"{path.name}: 不是 SVG")
                continue
            if b"viewBox" not in data:
                warn(f"{path.name}: SVG 缺 viewBox，无法统一缩放")
        digest = hashlib.sha256(data).hexdigest()
        if digest in digests:
            other = digests[digest]
            mine = shared.get(path.stem)
            if mine is not None and mine == shared.get(other.rsplit(".", 1)[0]):
                hit_groups.add(mine)
            else:
                warn(f"{path.name}: 与 {other} 内容重复")
        else:
            digests[digest] = path.name
    for g in sorted(set(shared.values()) - hit_groups):
        warn(f"logo-shared.tsv 第 {g} 组已不再重复，可清理")
    referenced = {ch["number"] for ch in channels if ch["number"] in present}
    for stem in sorted(present - referenced):
        warn(f"{stem}: 未被任何频道引用")
    missing_source = [ch["number"] for ch in channels
                      if ch["number"] in present
                      and not (ch.get("refs") or {}).get("logoSource")]
    if missing_source:
        warn(f"{len(missing_source)} 张台标缺来源 URL（channels[].refs.logoSource）")


def check_history(doc: dict) -> None:
    """校验 data/channels/history.json：事件字段、枚举、日期、信源、channelId。"""
    if not HISTORY.exists():
        err("缺少 data/channels/history.json")
        return
    try:
        hist = load(HISTORY)
    except json.JSONDecodeError as exc:
        err(f"data/channels/history.json 不是合法 JSON: {exc}")
        return
    if hist.get("schema") != "cnrtinfos/channel-history/v1":
        err(f"history schema 标识错误: {hist.get('schema')!r}")
    events = hist.get("events")
    if not isinstance(events, list):
        err("history: events 必须是数组")
        return
    channel_ids = {ch.get("id") for ch in doc.get("channels") or []}
    seen: set[str] = set()
    types = {"launch", "close", "revive", "rename", "revamp", "frequency_change", "merge", "move", "other"}
    for ev in events:
        label = ev.get("eventId") or "?"
        for key in ("eventId", "channelName", "type", "status", "sourceUrl", "sourceTier", "evidenceLevel"):
            if not ev.get(key):
                err(f"history: {label} 缺少字段 {key}")
        eid = ev.get("eventId")
        if eid in seen:
            err(f"history: eventId 重复: {eid}")
        seen.add(eid)
        if ev.get("type") not in types:
            err(f"history: {label} 的 type 不合法: {ev.get('type')!r}")
        if ev.get("status") not in ("candidate", "verified"):
            err(f"history: {label} 的 status 不合法: {ev.get('status')!r}")
        if ev.get("sourceTier") not in (1, 2, 3):
            err(f"history: {label} 的 sourceTier 不合法: {ev.get('sourceTier')!r}")
        if ev.get("evidenceLevel") not in ("A", "B", "C"):
            err(f"history: {label} 的 evidenceLevel 不合法: {ev.get('evidenceLevel')!r}")
        url = ev.get("sourceUrl")
        if url and not re.match(r"^https?://", str(url)):
            err(f"history: {label} 的 sourceUrl 不是 http(s) URL: {url!r}")
        for key in ("effectiveDate", "announcedAt"):
            value = ev.get(key)
            if value and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(value)):
                err(f"history: {label} 的 {key} 不是 YYYY-MM-DD: {value!r}")
        cid = ev.get("channelId")
        if cid and cid not in channel_ids:
            err(f"history: {label} 的 channelId 不在 channels.json: {cid}")
        if ev.get("status") == "verified":
            if not cid:
                err(f"history: {label} 为 verified 但没有 channelId")
            if not (ev.get("effectiveDate") or ev.get("announcedAt")):
                err(f"history: {label} 为 verified 但没有日期")
            if ev.get("sourceTier") == 3:
                warn(f"history: {label} 为 verified 但来源仍是层级 3")
            if ev.get("evidenceLevel") == "C":
                warn(f"history: {label} 为 verified 但证据仍是 C")


def check_devices() -> None:
    """校验 data/devices/brands.json：品牌/型号引用、logo 文件与 PNG 契约。"""
    if not BOXES.exists():
        warn("缺少 data/devices/brands.json，跳过设备品牌库校验")
        return
    try:
        doc = load(BOXES)
    except json.JSONDecodeError as exc:
        err(f"data/devices/brands.json 不是合法 JSON: {exc}")
        return
    if doc.get("schema") != "cnrtinfos/devices/v1":
        err(f"devices schema 标识错误: {doc.get('schema')!r}")
    brands = doc.get("brands") or []
    codes = [b.get("code") for b in brands]
    if len(codes) != len(set(codes)):
        err("devices: brand code 重复")
    code_set = set(codes)
    carrier_codes = {c.get("code") for c in doc.get("carriers") or []}
    source_ids = {s.get("id") for s in doc.get("sources") or []}
    model_ids = [m.get("id") for m in doc.get("models") or []]
    if len(model_ids) != len(set(model_ids)):
        err("devices: model id 重复")
    for b in brands:
        logo = b.get("logo")
        if not logo:
            err(f"devices: 品牌缺 logo 字段 {b.get('code')}")
            continue
        path = ROOT / logo
        if not path.exists():
            err(f"devices: 品牌 logo 不存在 {logo}")
            continue
        data = path.read_bytes()
        if data[:8] != PNG_MAGIC:
            err(f"devices: {logo} 不是真 PNG")
            continue
        width = struct.unpack(">II", data[16:24])[0]
        if width < MIN_WIDTH:
            warn(f"devices: {logo} 宽度 {width}px < {MIN_WIDTH}px")
    for m in doc.get("models") or []:
        if m.get("brand") not in code_set:
            err(f"devices: model {m.get('id')} 的 brand 无效")
        for c in m.get("carriers") or []:
            if c not in carrier_codes:
                err(f"devices: model {m.get('id')} 的 carrier 无效: {c}")
        for r in m.get("refs") or []:
            if r not in source_ids:
                err(f"devices: model {m.get('id')} 的 ref 未登记: {r}")
    for cm in doc.get("carrierModels") or []:
        for v in cm.get("vendors") or []:
            if v not in code_set:
                err(f"devices: carrierModel {cm.get('id')} 的 vendor 无效: {v}")


def check_models() -> None:
    """校验 data/devices/models.json：品牌/来源/图片路径与统计口径。"""
    if not BOXES_MODELS.exists():
        warn("缺少 data/devices/models.json，跳过机型详情库校验")
        return
    try:
        doc = load(BOXES_MODELS)
    except json.JSONDecodeError as exc:
        err(f"data/devices/models.json 不是合法 JSON: {exc}")
        return
    if doc.get("schema") != "cnrtinfos/devices/models/v1":
        err(f"models schema 标识错误: {doc.get('schema')!r}")
    brands = doc.get("brands") or []
    brand_codes = [b.get("code") for b in brands]
    if len(brand_codes) != len(set(brand_codes)):
        err("models: brand code 重复")
    source_ids = [s.get("id") for s in doc.get("sources") or []]
    if len(source_ids) != len(set(source_ids)):
        err("models: source id 重复")
    source_set = set(source_ids)
    model_ids = [m.get("id") for m in doc.get("models") or []]
    if len(model_ids) != len(set(model_ids)):
        err("models: model id 重复")
    for m in doc.get("models") or []:
        if m.get("brand") not in set(brand_codes):
            err(f"models: {m.get('id')} 的 brand 无效: {m.get('brand')!r}")
        for r in m.get("refs") or []:
            if r not in source_set:
                err(f"models: {m.get('id')} 的 ref 未登记: {r}")
        for img in m.get("images") or []:
            path = img.get("path")
            if not path:
                continue
            p = ROOT / path
            if not p.exists():
                err(f"models: {m.get('id')} 的图片不存在: {path}")
    stats = doc.get("stats") or {}
    if stats.get("models") != len(model_ids):
        err(f"models: stats.models={stats.get('models')} 与 models 数量 {len(model_ids)} 不一致")
    if stats.get("brands") != len(brand_codes):
        err(f"models: stats.brands={stats.get('brands')} 与 brands 数量 {len(brand_codes)} 不一致")
    if stats.get("withImages") != sum(1 for m in doc.get("models") or [] if m.get("images")):
        err("models: stats.withImages 与 images 非空机型数不一致")


def check_websites() -> None:
    """校验 data/websites/websites.json 与 images/websites 的图标引用。"""
    if not WEBSITES.exists():
        warn("缺少 data/websites/websites.json，跳过网站目录校验")
        return
    try:
        doc = load(WEBSITES)
    except json.JSONDecodeError as exc:
        err(f"data/websites/websites.json 不是合法 JSON: {exc}")
        return
    if doc.get("schema") != "cnrtinfos/websites/v1":
        err(f"websites schema 标识错误: {doc.get('schema')!r}")
    sites = doc.get("sites") or []
    ids = [s.get("id") for s in sites]
    domains = [s.get("domain") for s in sites]
    if len(ids) != len(set(ids)):
        err("websites: id 重复")
    if len(domains) != len(set(domains)):
        err("websites: domain 重复")
    for s in sites:
        label = s.get("id") or s.get("name") or "?"
        for key in ("id", "name", "domain", "url", "company", "description", "logo", "logoFormat"):
            if not s.get(key):
                err(f"websites: {label} 缺少字段 {key}")
        types = s.get("types") or []
        if not isinstance(types, list) or not types or any(t not in ("video", "audio", "live") for t in types):
            err(f"websites: {label} 的 types 不合法")
        if s.get("ownership") not in ("state", "state-invested", "private"):
            err(f"websites: {label} 的 ownership 不合法: {s.get('ownership')!r}")
        nl = s.get("networkLicense")
        if nl is not None:
            if not isinstance(nl, dict) or not (nl.get("holder") or nl.get("note")):
                err(f"websites: {label} 的 networkLicense 需有 holder 或有 note 说明为何未映射")
            else:
                no = nl.get("no")
                if no is not None and not re.fullmatch(r"\d{6,9}", str(no)):
                    err(f"websites: {label} 的许可证号格式不合法: {no!r}")
                issued = nl.get("issuedAt")
                if issued is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(issued)):
                    err(f"websites: {label} 的发证日期格式不合法: {issued!r}")
        logo = s.get("logo")
        if logo:
            path = ROOT / logo
            if not path.exists():
                err(f"websites: {label} 的图标不存在: {logo}")
            elif path.suffix.lower() not in (".png", ".svg"):
                err(f"websites: {label} 图标格式不合法: {logo}")
            elif s.get("logoFormat") and s.get("logoFormat") != path.suffix.lower().lstrip("."):
                err(f"websites: {label} 的 logoFormat 与文件后缀不一致")


def main() -> int:
    check_no_streams()
    if not FULL.exists():
        err("dist/cnrtinfos.json 不存在，先跑 python scripts/build.py")
        report()
        return 1
    doc = load(FULL)
    if doc.get("schema") != "cnrtinfos/v1":
        err(f"schema 标识错误: {doc.get('schema')!r}")
    check_schema(doc)
    check_channels(doc)
    check_frequencies(doc)
    check_min(doc)
    check_logos(doc)
    check_published_devices()
    check_published_websites()
    if DATA.is_dir():
        check_history(doc)
        check_refs(doc)
        check_devices()
        check_models()
        check_websites()
    else:
        warn("未找到 data/：按仅产物模式校验（跳过快照 / 沿革 / 真源一致性检查）")
        if not has_jsonschema():
            warn("仅产物模式未安装 jsonschema：schema 校验已跳过，退出码 0 不代表 schema 通过")
        check_media_assets()
    return report()


def report() -> int:
    for w in warnings[:40]:
        print(f"WARN {w}")
    if len(warnings) > 40:
        print(f"WARN ... 另有 {len(warnings) - 40} 条")
    for e in errors:
        print(f"ERROR {e}")
    print(f"done: {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
