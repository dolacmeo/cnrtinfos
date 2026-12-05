# CNRTINFOS · 中国广播电视信息库

> 一个**纯数据**的中国广播电视频道信息仓库：频道名录、唯一 ID、台标、广播频率、运营商、设备品牌。
> **不包含任何直播源、播放地址或鉴权信息。**
>
> 数据基准：国家广播电视总局《地级以上广播电视播出机构及频道频率名录》等 5 份名录**截至 2026-11-30**、
> 《经批准可使用频率频道表》FM/MW（**表内更新至 2016-09-30**）、《信息网络传播视听节目许可证》持证机构目录（2025-07-28）。
> 原件连同 sha256 留档在 `data/cnnrta/raw/2026-11/`（2026-09 版同时保留），本仓库数据最后更新于 **2026-12-04**。
> 频道条目逐条依据的名录月份见各自的 `refs.nrta`（多数为 2026-09）。
> **权威口径**：中国的播出机构、频道频率、网络视听持证都是行政许可事项，凡总局已公布的数据
> 一律以其为**最终依据**；台站官网、省局公示、百科、聚合站、社区库只能补总局未覆盖的字段，不得推翻。

## 是什么

- 2,124 条频道记录（电视 1,114 + 广播 1,010），每条一个台号（国内 / 港澳台 10 位）+ 一个永不改变的字符串 ID
- 港澳台频道：`name` / `group` 保留繁体，`nameHans` / `groupHans` 提供简体，便于检索与展示
- 1,371 条频道带别名（名称规则派生 + 省级频道网络简称 + 旧称/简称人工补录），来源标记可区分
- 台标原始版 1,601 张（按台号命名，PNG / SVG）；另有 523 个频道暂无台标，缺口允许长期空缺（口径见 [docs/decisions.md](docs/decisions.md)）
- 广播频率 2,508 条，覆盖 943 个广播频道（来源含总局《经批准可使用频率频道表》、江苏省局 2024 年在播频率名录，以及百科、聚合站等参考来源；逐条带来源与来源层级）
- 播出机构名录（411 家持证台：持证号、电视/广播频道数）与广电总局原始名录快照：地级以上 386 家、教育台 25 家、付费频道 72 条、移动数字电视 32 条、县级机构 2,097 家、FM/MW 发射记录 9,683 条、《信息网络传播视听节目许可证》持证机构 403 家
- 中国移动 / 中国电信 / 中国联通 / 中国广电 品牌标识
- 24 张设备商 LOGO（`images/vendors/`）；`data/devices/models.json` 收录 25 个品牌、290 个机型的详细信息（型号、归属运营商、发布/量产周期、系统版本、硬件规格与产品图片）
- 用户端法规 17 份（服务 / 设备 / 播出频段 / 监督 / 公共服务），另有参考档 27 份（边界 6 + 法务 21，不进主库）；用户指南见 [docs/regulations-user.md](docs/regulations-user.md)

## 不是什么

- ❌ 不含 m3u/m3u8、播放地址、IP、鉴权参数
- ❌ 不提供抓取工具或破解手段
- ❌ 不保证台标为最新官方版本

## 快速开始

```bash
# 依赖（构建/校验脚本）
pip install -r requirements.txt

# 全量元信息
jq '.stats' dist/cnrtinfos.json

# IPTV 机型详情库统计
jq '.stats' data/devices/models.json

# 精简列表
jq -r '.channels[] | [.number, .name] | @tsv' dist/channels.min.json | head


# 别名生成/校验（derived + curated）
python scripts/gen_aliases.py --report

# 总局表 → 快照 → 播出机构表（改源表后重建；--check 只比对）
python scripts/gen_cnnrta.py --month 2026-11
python scripts/gen_broadcasters.py

# 改完数据后重建 dist（dist 是产物，不要手改）
python scripts/build.py

# 审核台（生成后双击 tools/review.html；直写模式用 tools/review-server.cmd）
python scripts/gen_review.py

# 校验（贡献前必跑，CI 同款）
python scripts/validate.py


# 单元测试
python -m unittest discover -s tests -p "test_*.py"
```

## 目录

| 路径 | 说明 |
|---|---|
| `data/cnnrta/` | 广电总局名录：解析快照 `YYYY-MM.json`；`raw/<月>/` 存原始表（字节原样）与 `manifest.tsv`（sha256 / 发布页 / 自述日期） |
| `data/channels/channels.json` | 频道表**真源**（改数据改这里，不要手改 dist） |
| `data/channels/broadcasters.json` | 清洗后的播出机构表（prefecture / county / mobile） |
| `dist/` | 发布产物：全量 JSON / 精简 JSON / JSON Schema，由 `scripts/build.py` 生成，不手改 |
| `images/channels/raw/`、`refine/`、`final/`、`x256/` | 台标四态：原始（SVG 优先 / PNG）/ 去背景规范尺寸 / 512 成品 / 256 透明方块图，文件名 = 台号 |
| `data/provider/carriers.json` | 运营商元信息；品牌标识存 `images/carriers/` |
| `data/devices/` | IPTV 设备品牌库（24 品牌）与机型详情库（25 品牌 / 290 机型 / 271 张产品图） |
| `data/websites/websites.json` | 在线视频 / 音频 / 直播网站目录（名称、域名、公司、简介、图标） |
| `images/` | 统一图片库：`channels/` 频道 LOGO、`carriers/` 运营商 LOGO、`vendors/` 设备商 LOGO、`devices/` 设备照片、`icons/` 图标、`websites/` 网站图标 |
| `data/provider/` | 服务商数据：运营商 carriers.json 与说明 |
| `docs/` | **目录与存放规范**、ID 规则、数据模型、台标规格、数据来源、口径与决策（[decisions.md](docs/decisions.md)） |
| `scripts/` | 构建、台号生成、别名生成、名称匹配、台标校验、全量校验 |

各类文件放哪里、怎么命名、是不是产物，见 [docs/structure.md](docs/structure.md)。

## 唯一 ID

两套 ID + 一个外部对齐码，各有用途：

| ID | 示例 | 稳定性 | 用途 |
|---|---|---|---|
| `number` 台号 | `0000000001` | 随区划调整可能变，变更写迁移表 | 排序、分省、播放器索引 |
| `id` | `cctv1.cn` | 永不变 | 外部引用 |
| `refs.nrtaCode` 国标码 | `3100001001` | 随季度名录变（位置型） | 对接 CVB 等外部系统；仅公共电视频道 |

台号 = `[区划6][类型1][编号3]`。`id` 为域名式小写串（英文简写优先，其次拼音首字母）。两套规则详见 [docs/id-spec.md](docs/id-spec.md)。
国标码 = `[播出机构许可证7位][节目设置序号3位]`（GY/T 418-2024 附录 A），实测 924 条；与台号同为 10 位数字但**语义不同**，有 56 例同形，不得混用。


旧 `id` → 新 `id` 的映射表在 `data/channels/id-migration.tsv`；已对外发布但不符合生成规则的 `id` 固定在 `data/channels/id-pinned.txt`，不再变动。

## 授权

- 代码与脚本：MIT（见 [LICENSE](LICENSE)）
- 整理数据（channels / broadcasters / JSON 发布物）：CC BY 4.0
- 广电总局原始名录、台标、运营商标识：**版权归原权利人**，本仓库仅作收录与格式整理，收到权利人通知即删除（见 [DISCLAIMER.md](DISCLAIMER.md)）

---

# CNRTINFOS · China Broadcasting & TV Information

> A **data-only** repository of Chinese broadcast/TV channels: directory, unique IDs, logos, carriers and set-top-box brands.
> **Contains no live streams, playback URLs or credentials.**

## What it is

- 2,124 channels (1,114 TV + 1,010 radio), each with a number (10 digits domestic / HMT) and an immutable string ID
- 2,508 radio frequencies across 943 radio channels
- 1,601 original logos named by channel number
- Broadcaster registry (411 licensed stations) and the NRTA source snapshot (386 prefecture-level stations, 25 education stations, 72 paid channels, 32 mobile DTV channels, 2,097 county-level bodies, 9,683 FM/MW transmitter records, 403 network audio-visual licensees)
- 17 user-facing regulations (service / devices / broadcast-frequencies / supervision / public service), with 27 reference files (boundary / legal, not in the main set); user guide: [docs/regulations-user.md](docs/regulations-user.md)

> Baseline: NRTA listings **as of 2026-11-30**; the FM/MW transmitter tables state **2016-09-30** internally. Originals with sha256 live in `data/cnnrta/raw/2026-11/` (the 2026-09 set is kept too); data last updated **2026-12-04**.
- Carrier brand assets (China Mobile / Telecom / Unicom / Broadnet)

## What it is not

- ❌ No m3u/m3u8, no playback URL, no IP, no credentials
- ❌ No scraping tools or bypass methods
- ❌ Logos are not guaranteed to be the latest official artwork

## Layout

`data/` published JSON · `images/` all logos and device photos · `data/provider/` service index · `docs/` specs · `scripts/` tooling.

## License

Code MIT · curated data CC BY 4.0 · NRTA raw records and logos remain with their respective rights holders. See [DISCLAIMER.md](DISCLAIMER.md).
