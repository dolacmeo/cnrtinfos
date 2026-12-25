# CNRTINFOS · 中国广播电视信息库

> 一个**纯数据**的中国广播电视频道信息仓库：频道名录、唯一 ID、台标、广播频率、运营商、设备品牌。
> **不包含任何直播源、播放地址或鉴权信息。**
>
> 数据基准：国家广播电视总局《地级以上广播电视播出机构及频道频率名录》等 5 份名录**截至 2026-11-30**、
> 《经批准可使用频率频道表》FM/MW（**表内更新至 2016-09-30**）、《信息网络传播视听节目许可证》持证机构目录（2025-07-28）。
> 原件连同 sha256 留档在 `data/cnnrta/raw/2026-11/`（2026-09 版同时保留）。
> 频道条目逐条依据的名录月份见各自的 `refs.nrta`（多数为 2026-09）。
> **权威口径**：中国的播出机构、频道频率、网络视听持证都是行政许可事项，凡总局已公布的数据
> 一律以其为**最终依据**；台站官网、省局公示、百科、聚合站、社区库只能补总局未覆盖的字段，不得推翻。
>
> 最新 Release **20261225**（版本号即发布日，格式 `YYYYMMDD`）；`main` 当前内容尚未发布。

## 是什么

- 4,540 条频道记录（电视 2,736 + 广播 1,804），每条一个台号（国内 / 港澳台 10 位）+ 一个永不改变的字符串 ID
- 港澳台频道：`name` / `group` 保留繁体，`nameHans` / `groupHans` 提供简体，便于检索与展示
- 2,374 条频道带别名（名称规则派生 + 省级频道网络简称 + 旧称/简称人工补录），来源标记可区分
- 台标原始版 2,083 张（按台号命名，PNG / SVG）；另有 2,457 个频道暂无台标，缺口允许长期空缺（口径见 [docs/decisions.md](docs/decisions.md)）
- 广播频率 3,122 条，覆盖 1,348 个广播频道（来源含总局《经批准可使用频率频道表》、江苏省局 2024 年在播频率名录，以及百科、聚合站等参考来源；逐条带来源与来源层级）
- 播出机构名录（411 家持证台：持证号、电视/广播频道数）与广电总局原始名录快照：地级以上 386 家、教育台 25 家、付费频道 72 条、移动数字电视 32 条、县级机构 2,097 家、FM/MW 发射记录 9,683 条、《信息网络传播视听节目许可证》持证机构 403 家
- 中国移动 / 中国电信 / 中国联通 / 中国广电 品牌标识；24 张设备商 LOGO；`data/devices/models.json` 收录 25 个品牌、290 个机型
- 用户端法规 17 份（服务 / 设备 / 播出频段 / 监督 / 公共服务），另有参考档 27 份（边界 6 + 法务 21，不进主库）；用户指南见 [docs/regulations-user.md](docs/regulations-user.md)
- **可直接嵌入网页**的分媒体数据、台标索引、样式表与页面脚本，用法见 [docs/web-assets.md](docs/web-assets.md)

## 不是什么

- ❌ 不含 m3u/m3u8、播放地址、IP、鉴权参数
- ❌ 不提供抓取工具或破解手段
- ❌ 不保证台标为最新官方版本

## 文件结构

```
.
├── dist/                     发布产物（全部由脚本生成，不手改）
│   ├── cnrtinfos.json        全量：频道 + 播出机构 + 运营商 + 来源
│   ├── channels.min.json     精简列表
│   ├── schema.json           JSON Schema（定义段含 devices / websites）
│   ├── devices.json          设备库：品牌 / LOGO 目录 + 机型详情
│   ├── websites.json         网站目录：名称、域名、图标路径与来源
│   ├── tv.json               电视频道 2,736 条（含 stats / sources）
│   ├── radio.json            广播频道 1,804 条（含 stats / sources）
│   ├── logos-tv.json         电视台标索引（raw / x256 / 雪碧图坐标 + missing）
│   ├── logos-radio.json      广播台标索引
│   ├── cnrtinfos.css         样式表：台标 / 图标 / 网站 / 厂商 / 运营商
│   └── cnrtinfos.js          页面脚本：自动挂载、按需加载
├── images/                   全部图片资产
│   ├── channels/
│   │   ├── raw/<台号>.png|.svg      台标原图（2,083）
│   │   ├── x256/<台号>.png|.webp    256 方块图（2,083）
│   │   ├── matrix/sprite-*.png|.webp  雪碧图（18 张，每张 .png + .webp）
│   │   ├── matrix/index.json        雪碧图坐标索引
│   │   ├── refine/                  人工调整过的图（250）
│   │   └── doubt/                   台标存疑池
│   ├── carriers/             运营商标志（浅色 + 深色，SVG + PNG）
│   ├── vendors/              设备商 LOGO（24）
│   ├── websites/             网站图标
│   ├── icons/tabler-icons/   图标（outline 86 / filled 29）
│   └── devices/              设备实物照片（机型详情 `images[]` 指向这里）
├── data/                     数据真源（改数据改这里）
│   ├── channels/channels.json        频道真源
│   ├── channels/broadcasters.json    播出机构
│   ├── channels/history.json         频道沿革
│   ├── cnnrta/                       总局名录快照 + raw/ 原始表
│   ├── provider/carriers.json        运营商
│   ├── devices/brands.json           设备品牌
│   ├── devices/models.json           机型详情
│   ├── websites/websites.json        网站目录
│   └── regulations/                  法规
├── web/                      Web 资源源文件
│   ├── cnrtinfos.base.css            样式表基础（类名与占位图）
│   └── cnrtinfos.js                  页面脚本源
├── docs/                     规格、口径、来源与使用说明
├── scripts/                  构建、生成、校验、打包
├── tests/                    单元测试
├── tools/                    审核台
└── tmp/                      临时目录（不入库）
```

各类文件放哪里、怎么命名、是不是产物，见 [docs/structure.md](docs/structure.md)。

## 静态文件使用

本仓库的 `dist/` 与 `images/` 是**可直接静态托管**的普通文件，不依赖服务端、不依赖构建工具。
有三种拿法：

### 方式一：jsDelivr（推荐，免下载）

```html
<!-- 最新版：指向 latest 标签，随发布更新；锁定版本用日期标签 -->
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.css">
<script src="https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.js" defer></script>

<!-- 需要可读的源码就换 full/；锁定版本用日期标签 -->
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@20261225/full/cnrtinfos.css">
```

- 产物**只以标签发布**，仓库不保留产物分支：自包含静态目录（约 220 MB / 约 4,550 个文件），
  含数据、样式表、脚本与全部图片；
- 根下并列 **`full/`（带缩进 JSON + 未压缩 CSS / JS）与 `min/`（紧凑 JSON + 压缩 CSS / JS）**，
  文件名相同，换目录名即可切换；两版共用 `images/`，样式表用相对路径 `../images/…`，
  因此**单独引用这一个 CSS 就能显示全部台标**；
- 滚动标签 `latest` 指向最新一版，日期标签 `20261225` 锁定该版且不可变；
- 更新后刷新缓存：`curl https://purge.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest`；
- jsDelivr 单仓库有 50 MB 包体上限，本快照约 220 MB，未命中边缘缓存的个别文件可能偶发 403；
  需要全量稳定访问时以 Release 包或自托管为准。

### 方式二：下载 Release 压缩包

从 [Releases](https://github.com/dolacmeo/cnrtinfos/releases/latest) 下载后解压，保持目录结构即可：

```
cnrtinfos-20261225.zip         数据 + 样式表 + 脚本 + 雪碧图 / 台标 / 网站 / 厂商 / 运营商 / 图标 / 设备照片（约 200 MB）
cnrtinfos-logos-20261225.zip   README + 台标原图 images/channels/raw/（约 174 MB）
SHA256SUMS.txt                 两个 zip 与嵌入清单的 sha256
EMBED-MANIFEST.txt             最小嵌入清单的逐文件 sha256（sha256sum -c 可直接校验）
```

解压后目录与仓库一致（`dist/` 与 `images/` 同级），直接引 `dist/cnrtinfos.css`（完整版）或
`dist/cnrtinfos.min.css`（压缩版）即可。

### 方式三：克隆仓库本地引用

```bash
git clone https://github.com/dolacmeo/cnrtinfos.git
```

```html
<!-- 完整版；压缩版把文件名换成 cnrtinfos.min.css / cnrtinfos.min.js -->
<link rel="stylesheet" href="./cnrtinfos/dist/cnrtinfos.css">
<script src="./cnrtinfos/dist/cnrtinfos.js" defer></script>

<!-- 台标：写台号即可 -->
<i class="cnrt-logo cnrt-ch-0000000001 cnrt-logo--lg"></i>

<!-- 或交给脚本挂载 -->
<span data-cnrt-logo="0000000001" data-cnrt-size="lg"></span>
<span data-cnrt-channel="cctv1.cn" data-cnrt-label="name"></span>
```

**关键约束**：样式表里的图片路径是相对 `dist/` 的 `../images/…`，所以
`dist/` 与 `images/` **必须保持同级**。只想复制一个 `cnrtinfos.css` 而不带 `images/` 时，
台标会回落到透明底灰线占位图，图标与品牌标志也会缺图。

用 `fetch` 加载 JSON 需要 HTTP(S) 环境，直接双击 `file://` 打开会因同源策略失败，
本地预览请用任意静态服务器：

```bash
python -m http.server 8000   # 然后访问 http://127.0.0.1:8000/
```

完整的类名、尺寸、JS API 与事件见 **[docs/web-assets.md](docs/web-assets.md)**。

## 快速开始（构建与校验）

```bash
# 依赖（构建/校验脚本）
pip install -r requirements.txt

# 全量元信息
jq '.stats' dist/cnrtinfos.json

# 精简列表
jq -r '.channels[] | [.number, .name] | @tsv' dist/channels.min.json | head

# 改完数据后重建 dist（dist 是产物，不要手改）
python scripts/build.py          # 全量 / 精简 / Schema / devices.json / websites.json

# 分媒体数据 + 台标索引 + 样式表 + 页面脚本（需先跑 build.py）
python scripts/build_web.py
python scripts/build_web.py --check

# 频率源表 / 弱来源清单门禁（CI 同款）
python scripts/gen_frequencies.py --check
python scripts/gen_frequency_verify.py --check

# 校验（贡献前必跑，CI 同款；退出码 0 = 产物可用）
python scripts/validate.py

# 文档里的统计数字以这里为准（只读，不写盘）
python scripts/doc_stats.py

# 单元测试
python -m unittest discover -s tests -p "test_*.py"
```

脚本的输入、输出、退出码与「是否写盘」见 [docs/scripts.md](docs/scripts.md)；运行 `validate.py` 退出码 0 即产物可用。

发布相关（维护者）：

```bash
python scripts/package_release.py --version 20261225    # 打 zip + SHA256SUMS + Release 正文
python scripts/build_cdn.py --version 20261225 --ref main --push       # 推送日期标签与 latest
python scripts/publish_github.py --tag 20261225 --use-git-credential \
  --assets tmp/release/*.zip tmp/release/SHA256SUMS.txt tmp/release/EMBED-MANIFEST.txt
```

## 目录

| 路径 | 说明 |
|---|---|
| `data/cnnrta/` | 广电总局名录：解析快照 `YYYY-MM.json`；`raw/<月>/` 存原始表（字节原样）与 `manifest.tsv`（sha256 / 发布页 / 自述日期） |
| `data/channels/channels.json` | 频道表**真源**（改数据改这里，不要手改 dist） |
| `data/channels/broadcasters.json` | 清洗后的播出机构表（prefecture / county / mobile） |
| `dist/` | 发布产物：全量 / 精简 / Schema、设备库 `devices.json`、网站目录 `websites.json`、分媒体 `tv.json` / `radio.json`、台标索引 `logos-*.json`、`cnrtinfos.css` / `cnrtinfos.js`。全部由脚本生成 |
| `images/channels/raw/`、`x256/`、`matrix/` | 台标状态：原始（SVG 优先 / PNG）/ 256 透明方块图（PNG+WebP）/ 雪碧图（PNG+WebP） |
| `data/provider/carriers.json` | 运营商元信息；品牌标识存 `images/carriers/` |
| `data/devices/` | IPTV 设备品牌库（24 品牌）与机型详情库（25 品牌 / 290 机型 / 279 张产品图） |
| `data/websites/websites.json` | 在线视频 / 音频 / 直播网站目录（88 个站点） |
| `images/` | 统一图片库：`channels/` 台标、`carriers/` 运营商、`vendors/` 设备商、`websites/` 网站、`icons/` 图标、`devices/` 设备照片 |
| `web/` | Web 资源**源文件**：`cnrtinfos.base.css`、`cnrtinfos.js`，由 `scripts/build_web.py` 写入 `dist/` |
| `docs/` | 目录规范、ID 规则、数据模型、台标规格、来源、口径与决策、Web 资源说明 |
| `scripts/` | 构建、台号生成、别名生成、台标校验、全量校验、Web / Release / CDN 打包 |

## 唯一 ID

两套 ID + 一个外部对齐码，各有用途：

| ID | 示例 | 稳定性 | 用途 |
|---|---|---|---|
| `number` 台号 | `0000000001` | 随区划调整可能变，变更写迁移表 | 排序、分省、播放器索引 |
| `id` | `cctv1.cn` | 永不变 | 外部引用 |
| `refs.nrtaCode` 国标码 | `3100001001` | 随季度名录变（位置型） | 对接 CVB 等外部系统；仅公共电视频道 |

台号 = `[区划6][类型1][编号3]`。`id` 为域名式小写串（英文简写优先，其次拼音首字母）。规则详见 [docs/id-spec.md](docs/id-spec.md)。
国标码 = `[播出机构许可证7位][节目设置序号3位]`（GY/T 418-2024 附录 A），实测 924 条；与台号同为 10 位数字但**语义不同**，有 56 例同形，不得混用。

旧 `id` → 新 `id` 的映射表在 `data/channels/id-migration.tsv`；已对外发布但不符合生成规则的 `id` 固定在 `data/channels/id-pinned.txt`，不再变动。

## 节目数据与 Web 资源

| 产物 | 说明 |
|---|---|
| `dist/tv.json` / `dist/radio.json` | 电视 2,736 / 广播 1,804 条，字段与全量产物一致，附 `stats` 与 `sources` |
| `dist/devices.json` | 设备库：24 个品牌 / 63 个型号（含 LOGO）+ 机型详情 25 品牌 / 290 机型 / 279 张实物图 |
| `dist/websites.json` | 网站目录：88 个站点的名称、域名、图标路径与来源 |
| `dist/logos-tv.json` / `logos-radio.json` | 台标文件路径 + 256 方块图 + 雪碧图坐标；`missing` 列出无图台号 |
| `dist/cnrtinfos.css` | 台标（雪碧图 / 单图 / 空占位）、Tabler 图标、网站 / 厂商 / 运营商标志 |
| `dist/cnrtinfos.js` | 自动挂载、按需加载频道元信息、自动插入样式表；无第三方依赖 |

覆盖率：台标 2,083 / 4,540（**45.88%**，电视 46.56% / 广播 44.84%）；广播频率 1,348 / 1,804（**74.72%**）。
详细口径与缺口说明见 [docs/web-assets.md](docs/web-assets.md)。

## 版本与发布

- 版本号 = 发布日期，格式 `YYYYMMDD`（如 `20261225`），一次发布一个日期版本；
- 日期标签（`20261225`）与滚动标签 `latest` 都打在**产物快照提交**上（只推标签，不留远端产物分支）；
- 该提交的提交信息 = Release 正文 = `RELEASE_NOTES.md`，逐条写明「本版内容」与「本版变化」；
- 产物快照由 `scripts/build_cdn.py` 生成（无历史的自包含目录），根下分 `full/` 与 `min/` 两个版本，换目录名即可切换；
- Release 附件为 `cnrtinfos-<版本>.zip`（数据 + 资源）与 `cnrtinfos-logos-<版本>.zip`（README + 台标原图），
  另有 `SHA256SUMS.txt` 与 `EMBED-MANIFEST.txt`（最小嵌入清单的逐文件 sha256，按包内字节计算，可 `sha256sum -c` 校验；
  `scripts/validate.py` 不在包里，从 main 取）；
- 发布物兼容承诺（只增字段、文件名稳定、日期标签不可变、`dist/` 与 `images/` 同级）见 [docs/decisions.md](docs/decisions.md) §9；
- Release 说明里的「最小嵌入清单」列出 `dist/`、`images/channels/{x256,matrix}/` 等必需文件与各自 sha256。

## 授权

- 代码与脚本：MIT（见 [LICENSE](LICENSE)）
- 整理数据（channels / broadcasters / JSON 发布物）：CC BY 4.0
- 广电总局原始名录、台标、运营商标识：**版权归原权利人**，本仓库仅作收录与格式整理，收到权利人通知即删除（见 [DISCLAIMER.md](DISCLAIMER.md)）

---

# CNRTINFOS · China Broadcasting & TV Information

> A **data-only** repository of Chinese broadcast/TV channels: directory, unique IDs, logos, carriers and set-top-box brands.
> **Contains no live streams, playback URLs or credentials.**
> Latest release **20261225** (version = release date, `YYYYMMDD`); `main` is not released yet.

## What it is

- 4,540 channels (2,736 TV + 1,804 radio), each with a number (10 digits domestic / HMT) and an immutable string ID
- 3,122 radio frequencies across 1,348 radio channels
- 2,083 original logos named by channel number
- Split per-media JSON (`dist/tv.json` / `dist/radio.json`), logo indices, a CSS stylesheet and an auto-mount script
- Broadcaster registry (411 licensed stations) and the NRTA source snapshot (386 prefecture-level stations, 25 education stations, 72 paid channels, 32 mobile DTV channels, 2,097 county-level bodies, 9,683 FM/MW transmitter records, 403 network audio-visual licensees)
- 17 user-facing regulations (service / devices / broadcast-frequencies / supervision / public service), with 27 reference files (boundary / legal, not in the main set)
- Carrier brand assets (China Mobile / Telecom / Unicom / Broadnet)
- Set-top-box library (`dist/devices.json`: 24 brands / 63 models with logos, plus a 290-model detail section) and a website directory (`dist/websites.json`: 88 sites with icon paths and sources)

> Baseline: NRTA listings **as of 2026-11-30**; the FM/MW transmitter tables state **2016-09-30** internally.
> Originals with sha256 live in `data/cnnrta/raw/2026-11/` (the 2026-09 set is kept too).

## What it is not

- ❌ No m3u/m3u8, no playback URL, no IP, no credentials
- ❌ No scraping tools or bypass methods
- ❌ Logos are not guaranteed to be the latest official artwork

## Using the static files

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.css">
<script src="https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.js" defer></script>

<span data-cnrt-logo="0000000001" data-cnrt-size="lg"></span>
<span data-cnrt-channel="cctv1.cn" data-cnrt-label="name"></span>
```

Two variants live side by side: `full/` (indented JSON, readable CSS/JS) and `min/` (compact JSON, minified CSS/JS).
Pin a release with `https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@20261225/min/cnrtinfos.css`.
See [docs/web-assets.md](docs/web-assets.md) for classes, sizes and the JavaScript API.
Script contracts (inputs, outputs, exit codes) are in [docs/scripts.md](docs/scripts.md);
published artifacts follow the compatibility promise in [docs/decisions.md](docs/decisions.md) §9.

## Layout

`data/` source data · `dist/` published artifacts · `images/` all logos and device photos ·
`web/` stylesheet and script sources · `docs/` specs · `scripts/` tooling.

## License

Code MIT · curated data CC BY 4.0 · NRTA raw records and logos remain with their respective rights holders. See [DISCLAIMER.md](DISCLAIMER.md).
