# 数据模型

发布物：`dist/cnrtinfos.json`（全量）、`channels.min.json`（精简）、`schema.json`（JSON Schema，`definitions` 段另含 devices / websites 两份定义）、
`devices.json`（设备库）、`websites.json`（网站目录）。

分媒体与 Web 产物（20261206 起）：`tv.json` / `radio.json`（分媒体频道数据）、`logos-tv.json` / `logos-radio.json`（台标索引）、
`cnrtinfos.css` / `cnrtinfos.js`（样式表与页面脚本）。结构与用法见 [web-assets.md](web-assets.md)。

## 顶层

```json
{
  "schema": "cnrtinfos/v1",
  "generatedAt": "2026-12-02",
  "sources": [
    { "id": "nrta-2026-09", "title": "广电总局名录快照", "fetchedAt": "2026-09", "path": "data/cnnrta/2026-09.json" },
    { "id": "nrta-2026-09-prefecture", "title": "地级以上广播电视播出机构及频道频率名录（截至2026年9月30日）",
      "url": "https://www.nrta.gov.cn/art/2026/10/14/art_69_74218.html",
      "fetchedAt": "2026-09-30", "publishedAt": "2026-10-14", "path": "data/cnnrta/raw/2026-09/prefecture.xlsx" }
  ],
  "stats": { "channels": 4540, "tv": 2736, "radio": 1804, "logos": 2044 },
  "idRule": "台号 10 位 = [区划6][类型1][编号3] …",
  "broadcasters": [],
  "carriers": [],
  "channels": []
}
```

`sources[]` 由 `raw/<月>/manifest.tsv` 生成：`fetchedAt` = 数据覆盖 / 表内自述截止日，
`publishedAt` = 总局页面发布日，`url` = 发布页，`path` = 仓库内归档文件；当前 15 项来源（快照 + 原始表）逐项登记。

## 频道记录

```json
{
  "id": "cctv1.cn",
  "number": "0000000001",
  "name": "CCTV-1 综合",
  "aliases": ["CCTV1", "中央1套", "综合频道"],
  "mediaType": "tv",
  "category": "general",
  "level": "central",
  "status": "active",
  "region": { "province": "中央", "gb": "000000" },
  "license": "3100001",
  "quality": { "max": "HD", "variants": ["HD", "SD"], "simulcast": true },
  "frequencies": [],
  "languages": ["zh-CN"],
  "refs": { "nrta": "2026-09", "aliasSource": "curated" }
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | 永不变更的字符串 ID |
| `number` | string | 台号：国内 / 港澳台 10 位；规则见 id-spec.md |
| `name` | string | 规范名称；港澳台保留当地繁体写法 |
| `nameHans` | string | 对应的简体中文名；港澳台必填 |
| `group` | string | 电视台 / 媒体集团名；港澳台必填，用于同组连续编号与排序 |
| `groupHans` | string | 电视台 / 媒体集团名的简体中文；港澳台必填 |
| `aliases` | string[] | 常见叫法（运营商/IPTV 叫法、旧名；由 `scripts/gen_aliases.py` 维护） |
| `mediaType` | `tv` | `radio` | 电视 / 广播 |
| `category` | string | 按 `mediaType` 取对应词表（电视 13 类 / 广播 14 类），见文末「分类」 |
| `level` | `central` \| `province` \| `city` \| `county` | 层级；港澳台用 `province` |
| `status` | `active` \| `closed` | 在播 / 已停播 |
| `region.province` | string | 省名或「中央」 |
| `region.gb` | string | 6 位区划码；国内为 GB/T 2260，港澳台 710000/810000/820000 |
| `license` | string\|null | 总局持证号；付费频道统一记为 `paid`（无公共持证号），未证实为 `null` |
| `quality.max` | `SD`\|`HD`\|`4K`\|`8K` | 最高清晰度 |
| `quality.variants` | string[] | 同播版本，如 `["HD","SD"]` |
| `quality.simulcast` | boolean | 是否高标清同播 |
| `frequencies` | object[] | 广播频率，见下 |
| `languages` | string[] | BCP-47 |
| 台标 | — | **不入 dist**：按 `images/channels/raw/<台号>.svg|.png`（SVG 优先）、`refine/`、`final/`、`x256/` 的 `<台号>.png` 约定取文件 |
| `refs` | object | 数据来源引用（含别名来源，见下） |
| `refs.nrta` | string | 该记录依据的总局名录快照月份，如 `2026-09` |
| `refs.nrtaLicense` / `refs.nrtaLevel` | string | 名录原文的许可证编号 / 台级别（`国家` `省` `省会` `地市` `单列市`） |
| `refs.nrtaProgram` | string | 名录原文的节目条目（频道名由此派生时留痕，如 `综合广播`、`综合广播（民族语）`） |
| `refs.nrtaCode` | string | GY/T 418-2024 附录 A 规定的频道编号：公共电视频道 10 位（7 位许可证 + 3 位节目设置序号），付费频道 8 位 `PT…`（公开表推不出，当前一律留空） |
| `refs.nrtaCodeMonth` | string | 该编号依据的名录快照月份；换季后按新快照重算 |
| `refs.nrtaCodeBasis` | string | `许可证:序号`（如 `3100001:001`），便于复算与审计 |
| `refs.nrtaCodeKind` | `public` \| `paid` | 编号所属命名空间 |
| `refs.frequencyUpdatedAt` | string | 该频道频率数据的**源表日期**；跨年度来源时用它标出代差，如 `2016-09-30` |
| `refs.aliasSource` | `derived` \| `curated` \| `mixed` | 别名来源：规则派生 / 网络人工 / 两者兼有；无别名时缺省 |
| `refs.aliasRefs` | object | curated 别名 → 来源 URL，逐条可追溯 |
| `refs.iptv` | object | 境内 IPTV / 互动电视 / 有线专有轮播 / 融媒自办 / 移动电视名录标记：`kind`、`operator`，移动电视另记 `nrtaListed`；名录见 `data/iptv/channels.tsv` |
| `refs.sourceListRefs` | string[] | 源清单 URL 列表（IPTV 名录频道的台标与社区源清单；条数记在 `refs.sourceLists`） |
| `refs.operatorSource` / `refs.operatorQuote` | string | 运营主体的一手依据 URL 与原文摘录（IPTV 名录频道） |
| `refs.paidLicense` | string | 总局《付费频道名录》许可证号（`PT…`），来自 2018-02 版等历史名录 |
| `refs.specialChannel` | string | 专用频道说明（如「卫星数字专用频道」） |
| `refs.closedAt` / `closedEvidence` / `closedSource` | string | 停播日期、依据与来源 URL |
| `refs.logoSourceEvidence` | string | 台标取自实拍截图时的说明（帧号与抓取日期） |

### 频道别名来源

`aliases` 由 `scripts/gen_aliases.py` 生成/合并，分两层：

| 来源 | 含义 | 生成方式 |
|---|---|---|
| `derived` | 名称规则派生的等价叫法，如「石家庄新闻综合频道」→「石家庄综合频道」、「天津交通广播」→「天津交通」 | 后缀规则（见脚本头注释）；**不跨地域简写**，避免把「北京文艺频道」推成全国通用的「文艺频道」 |
| `curated` | 人工修订、网络来源的简称/曾用名，或源清单里的原始写法，如「第一财经」「金鹰卡通」「CRI环球广播」 | `data/channels/aliases.curated.tsv`；网络/人工来源逐条带 URL，2026-12 补充批次来自 cnstream 源清单、无公开 URL，来源列留空并在 `note` 注明，原文另存 `refs.sourceName` |

- `refs.aliasSource` 记录该频道别名的整体来源：`derived` / `curated` / `mixed`；
- `refs.aliasRefs` 只记录 curated 别名，键为别名、值为来源 URL，便于逐条追溯；
- 没有别名的频道不写这两个字段。

```json
"refs": {
  "nrta": "2026-09",
  "aliasSource": "mixed",
  "aliasRefs": { "第一财经": "https://baike.baidu.com/item/…" }
}
```

`scripts/gen_aliases.py --check` 会校验：来源标记自洽、`aliasRefs` 指向的别名确实存在、同一 `mediaType` 下归一化名不与其他频道冲突。

## 频道沿革 history

`data/channels/history.json` 是独立模块，不放进 `dist/`，用于记录频道开播、停播、更名、改版、频率调整、合并等事件。

```json
{
  "schema": "cnrtinfos/channel-history/v1",
  "updatedAt": "2026-12-03",
  "events": []
}
```

事件字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `eventId` | string | 全库唯一，建议 `hist-<YYYYMMDD>-<3位序号>` |
| `channelId` | string\|null | 对应 `channels[].id`；`verified` 必填，`candidate` 可为空 |
| `channelName` | string | 事件发生时的频道名 |
| `number` | string\|null | 当时的台号，便于跨版本对照 |
| `type` | string | `launch` / `close` / `revive` / `rename` / `revamp` / `frequency_change` / `merge` / `move` / `other` |
| `effectiveDate` | `YYYY-MM-DD`\|null | 生效日期；未知留空 |
| `announcedAt` | `YYYY-MM-DD`\|null | 公布 / 公告日期 |
| `sourceUrl` | string | 必填，http(s) 信源 |
| `sourceTier` | 1\|2\|3 | 1 官方原始公告；2 官方二手 / 年鉴；3 线索站 |
| `evidenceLevel` | A\|B\|C | 证据强度 |
| `status` | `candidate`\|`verified` | 候选 / 已核验 |
| `from` / `to` | string\|null | 更名、改版、频率调整的前后值 |
| `note` | string | 补充说明 |

规则：

- 没有 `sourceUrl` 的事件不收录；
- `verified` 必须有 `channelId`，且 `effectiveDate` / `announcedAt` 至少一个；来源层级 3 或证据 C 的 `verified` 会告警；
- 86 条广播迷线索先留在 `data/channels/candidates/guangbomi-changes.tsv`；转入本表时标 `candidate` / `sourceTier=3` / `evidenceLevel=C`；
- 省局批复、总局公告、台站公告逐条回源后才升 `verified`；
- `scripts/validate.py` 的 `check_history` 校验字段、枚举、日期、信源和 `channelId`。

## 分辨率 quality

来源两处：

1. 总局名录备注，如「高标清同播」「高清.4K 超高清同播」；
2. 频道名中的 `高清` / `4K` / `超高清`。

映射：`高标清同播` → `max: HD, simulcast: true`；`4K` → `max: 4K`。

**名录未标注 → `quality: null`，表示「未证实」，不臆测为标清。** 目前 1,874 条为 `null`，234 条 HD，14 条 4K，2 条 8K。

## 关于码率（不收录）

码率是**流的属性**而不是频道属性：同一频道在移动/电信/联通/广电的 IPTV 码率不同，同省不同地区也可能不同。收进仓库必然过期，因此**不收录**，schema 中也没有该字段。

## 广播频率 frequencies

```json
"frequencies": [
  { "band": "FM", "value": 94.5, "unit": "MHz", "city": "北京" },
  { "band": "AM", "value": 828,  "unit": "kHz", "city": "北京" }
]
```

`band` 枚举：`FM` `AM` `MW` `SW` `DAB`；`FM`/`DAB` 的 `unit` 固定 `MHz`，`AM`/`MW`/`SW` 固定 `kHz`。`city` 为覆盖地区，全国覆盖写「全国」，多城市用「、」分隔。

数据来源分三类，汇总 URL 记入 `refs.frequencySources`（数组），逐条来源见 `data/channels/frequencies.tsv` 的 `source` 列，未证实的留空：

| 来源 | 层级 | 覆盖 | 说明 |
|---|---|---|---|
| 总局《经批准可使用频率频道表》FM / MW | 1 | 594 个频道 | 源表自述更新至 **2016-09-30**；`band` 记 `MW`（中波表）以区分来源；每个「波段 × 地级市」只保留功率最大的一座发射台，发射台名与功率留在 `frequencies.tsv` 的 `note` 列 |
| 总局《地级以上广播电视播出机构及频道频率名录》（2026-11） | 1 | 5 个频道 | 表内覆盖至 **2026-09-30**，发布页 2026-10-14（武汉、黄冈、长沙、张家界、黔江各 1 条） |
| 持证台官网（央广网「全国收听」页等）、省局公示、台站页 | 2 | 65 个频道 | 一城一频，`band` 记 `FM` 或 `AM`；含江苏省局 2024-05-20 表 59 条 |
| 百科、聚合站、广播迷、台标图面文字（视觉识别） | 3 | 413 个频道 | **仅参考**：存量保留、不下架，等更优来源（层级 1 / 2 且带公告日期）出现时替换；清单见 `candidates/frequency-need-verify.tsv` |

### 来源日期（`updatedAt` / `refs.frequencyUpdatedAt`）

`frequencies.tsv` 第 8 列 `updatedAt` 记**该来源自身的时间**：公告日期、页面日期或源表日期；
生成器取该频道各条中最晚的一个写入 `refs.frequencyUpdatedAt`，留空表示来源日期未记录（不臆测）。

同表第 9 列 `sourceTier` 记来源层级，生成器取该频道各条中最优者写入 `refs.frequencySourceTier`：

| `frequencySourceTier` | 含义 | 频道数 |
|---|---|---:|
| `1` | 总局频率表（2016-09-30 表 + 2026-11 名录，最终依据） | 848 |
| `2` | 持证台官网 / 省局公示 / 台站页（2026-12 起含江苏 2024 省局表） | 87 |
| `3` | 百科、聚合站、广播迷、台标图面（仅参考；**只在我们没有任何频率时采用**，出处写来源站） | 413 |

| 频道情况 | 条数 | `refs.frequencyUpdatedAt` |
|---|---:|---|
| 取自总局频率表（层级 1） | 594 | `2016-09-30`（该表自述更新日期，即总局这一版的发布时间） |
| 取自总局 2026-11 名录（层级 1） | 5 | `2026-09-30`（表内覆盖日，发布页 2026-10-14） |
| 取自江苏省局在播频率名录（层级 2） | 59 | `2024-05-20`（表内更新日期） |
| 早期采自持证台官网 / 台站页（层级 2） | 6 | 1 条 `2024-12-19`，5 条缺（只需补日期） |
| 采自百科 / 聚合站 / 广播迷 / 台标图面（层级 3） | 413 | 缺（站点无日期），已标来源 URL；层级不足但**保留**，等更优来源替换 |

430 行待改进记录见 `data/channels/candidates/frequency-need-verify.tsv`（413 个层级 3 + 17 个层级 2 缺日期；由 `scripts/gen_frequency_verify.py` 现算；两者都**不影响现有数据继续发布**）。

`data/channels/candidates/frequency-tsv-drift.tsv` 当前 0 条（表头保留）；原 62 个「TSV 与 channels.json 已知不一致」频道已逐条合并：38 条 tsv-only 补入 channels.json，31 条 json-more 补入 TSV，1 条来源差异按多源合并。
CI 只允许清单内台号暂不一致；新增漂移或清单过期会在 `gen_frequencies.py --check` 中报错。这是待核对债务，不是长期豁免。

总局这两张表的发布时间另在 `dist/cnrtinfos.json` 的 `sources` 段逐份标注：
`fetchedAt` 记数据覆盖/自述截止日，`publishedAt` 记总局页面发布日，`url` 记发布页。

现状：**1,348 个频道 / 3,122 条**频率，其中 913 个频道带来源日期；
仍无频率的 456 个广播频道（县级 173 / 省级 192 / 市级 84 / 中央 30），主要是县级台与港澳台同名台。生成器 `scripts/gen_frequencies.py`（TSV → channels.json）。

## 分类（category）

`category` **按 `mediaType` 分两套词表**，互不混用：电视按节目类型分，广播按频率定位分。
同义的旧取值已归并（早期 28 个取值里曾有 `general`/`comprehensive`、`movie`/`movies`、`life`/`lifestyle` 并存）。

### 电视 `tv`（13 类）

| 值 | 含义 | 并入的旧值 | 条数（2026-12 快照，仅供对照） |
|---|---|---|---|
| `general` | 综合、都市、生活频道 | comprehensive, general, lifestyle, life | 320 |
| `news` | 新闻、法治 | news, legislative | 258 |
| `sports` | 体育 | sports | 21 |
| `movie` | 电影、影视 | movies | 48 |
| `kids` | 少儿 | kids | 21 |
| `education` | 教育、教学频道 | education | 49 |
| `business` | 财经、经济 | business, economy | 45 |
| `science` | 科教、科普 | science | 25 |
| `culture` | 戏曲、文化、文艺、综艺 | culture, entertainment, music, literature | 42 |
| `agriculture` | 农业农村、乡村、三农 | agriculture | 8 |
| `shopping` | 购物（台号 800 段） | shopping | 19 |
| `paid` | 付费（台号 900 段） | paid | 63 |
| `other` | 境外/外语、纪录、军事、超高清、地方综合等 | foreign, documentary, military, traffic, elder, ethnic, travel, other | 98 |

### 广播 `radio`（14 类）

| 值 | 含义 | 并入的旧值 |
|---|---|---|
| `general` | 综合广播 | comprehensive, general |
| `news` | 新闻广播 | news, legislative |
| `traffic` | 交通广播 | traffic |
| `music` | 音乐广播 | music |
| `business` | 经济广播 | economy, business |
| `culture` | 文艺、戏曲、文化广播 | literature, entertainment, culture |
| `life` | 生活广播 | life, lifestyle |
| `agriculture` | 对农、乡村广播 | agriculture |
| `education` | 教育广播 | education |
| `sports` | 体育广播 | sports |
| `elder` | 老年广播 | elder |
| `ethnic` | 民族广播 | ethnic |
| `paid` | 付费广播（台号 900 段） | paid |
| `other` | 国际、旅游、影视、其他 | other, foreign, travel, movies |

### 与台号段的自洽

800–899 段 → `shopping`；900–999 段 → `paid`（名称含「购物」「乐思购」的记 `shopping`）；001–799 段不得出现 `shopping`/`paid`。
`scripts/validate.py` 会按 `mediaType` 取对应枚举校验，并拦段位冲突。

## 播出机构与运营商

`broadcasters` 取自 `data/channels/broadcasters.json` 的 `prefecture` 段（411 家），字段统一为小写驼峰：

```json
{ "province": "中央", "level": "国家", "name": "中央广播电视总台",
  "license": "3100001", "tvCount": 25, "radioCount": 20 }
```

`carriers` 取自 `data/provider/carriers.json`，只发布 `code / name / shortName / logo` 四个字段。

> 早期版本此处误用 `Province / Name / TvCount` 等首字母大写键，与 `schema.json` 不一致；2026-11 已统一为小写。
> `data/channels/broadcasters.json` 内部仍用首字母大写键，由 `build.py` 转小写后发布；`TvCount` / `RadioCount` 照抄名录原文的「电视频道」「广播频率」统计列（不是解析出的条目数），由 `scripts/gen_broadcasters.py` 从快照生成。

## 广电总局名录快照（`data/cnnrta/<月>.json`）

不进 dist，是 `scripts/gen_cnnrta.py` 从 `data/cnnrta/raw/<月>/*.xlsx` 解析出的产物，
同时是 `broadcasters.json` 与频道补录、频率补全的证据来源。

| 段 | 条数 | 字段 |
|---|---|---|
| `prefecture` | 386 | `prov` / `level` / `name` / `license` / `tv[]`（国内频道）/ `tvOverseas[]`（仅限境外落地）/ `radio[]` / `tvCount` / `radioCount` |
| `education` | 25 | `prov` / `level` / `name` / `license` / `sponsor`（设立主体）/ `tv[]` / `tvCount` |
| `paid` | 72 | `type`（全国覆盖的付费电视 / 省内覆盖的付费电视 / 全国覆盖的付费广播）/ `owner` / `name` |
| `mobile` | 32 | `owner` / `name` / `callSign` |
| `county` | 2,097 | `prov` / `name` / `license`（只有机构，无频道清单） |
| `fm` | 7,755 | `seq` / `prov` / `city` / `county` / `station` / `freq` / `power` / `program`（表内自述更新至 2016-09-30） |
| `mw` | 1,928 | 同上，`station` 为空（中波表无发射台名列） |
| `networkLicense` | 403 | `seq` / `unit`（《信息网络传播视听节目许可证》持证机构） |

> `prefecture` 段的 `tvOverseas[]` 属总局原表的分段字段（表内标「仅限境外落地」），随快照原样保留；
> 它与境外频道收录无关——本库不收录境外频道，该字段只作名录留档，不参与 `number` 分配与校验。

`tv` / `radio` 存名录原文条目（保留「（高标清同播）」这类标注，不做清洗），
`tvCount` / `radioCount` 存原表统计列；两者不等时以统计列为准。
命名与统计口径详见 [sources.md](sources.md)。

`fm` / `mw` / `networkLicense` 三张表**不随季度发布**：某季未归档时 `gen_cnnrta.py` 自动回溯
最近一个有归档的月份读取，并在快照顶层记 `carriedFrom`（如 `{"fm": "2026-09", ...}`）；
季度表（`prefecture` / `education` / `paid` / `mobile` / `county`）仍须齐备，缺一份即退出。

## IPTV 设备库（data/devices/brands.json）

2026-12 起**随发布物发布**为 `dist/devices.json`（由 `scripts/build.py` 组装），顶层 schema 为 `cnrtinfos/devices/v1`；
字段与真源一致，只补 `generatedAt`，并把机型详情库原样内嵌在 `detail` 段（schema `cnrtinfos/devices/models/v1`）：

| 字段 | 说明 |
|---|---|
| `brands[]` | 品牌；`type` 取 `vendor`（厂商）/ `operator`（运营商），`logo` 指向 `images/vendors/<code>.png`，`logoSource` 为原始下载地址 |
| `carriers[]` | 四大运营商的设备品牌名（移动高清 / 天翼高清 / 沃家电视 / 广电慧家） |
| `models[]` | 厂商型号；`carriers` 为该型号在哪些运营商渠道出现，`refs` 指向 `sources` |
| `carrierModels[]` | 运营商贴牌型号（如魔百和 M301H），`vendors` / `vendorCodes` 为代工厂与代工尾缀 |
| `sources[]` | 型号资料来源清单 |

`dist/devices.json` 的片段（品牌目录 + 内嵌详情，省略部分字段）：

```json
{
  "schema": "cnrtinfos/devices/v1",
  "generatedAt": "2026-12-25",
  "updatedAt": "2026-12-01",
  "stats": { "brands": 24, "models": 63, "carrierModels": 2, "logos": 24 },
  "carriers": [ { "code": "cm", "name": "中国移动", "boxBrand": "移动高清", "aliases": ["魔百和"] } ],
  "brands": [ { "code": "huawei", "name": "华为", "type": "vendor",
               "logo": "images/vendors/huawei.png", "logoSource": "https://…", "evidenceLevel": "A" } ],
  "models": [ { "id": "huawei-ec6108v8", "brand": "huawei", "model": "EC6108V8",
               "series": "华为 EC6108", "carriers": ["ct", "cu"], "refs": ["jd-ec6108"] } ],
  "carrierModels": [ { "id": "cm-m301h", "carrier": "cm", "model": "M301H", "vendors": ["skyworth"] } ],
  "sources": [ { "id": "znds-m301h", "title": "…", "url": "https://…" } ],
  "detail": {
    "schema": "cnrtinfos/devices/models/v1",
    "stats": { "models": 290, "brands": 25, "withImages": 279 },
    "brands": [ { "code": "huawei", "name": "华为", "logo": "images/vendors/huawei.png", "modelCount": 23 } ],
    "models": [ { "id": "huawei-ec6106-v1", "brand": "huawei", "model": "EC6106V1",
                  "images": [ { "path": "images/devices/huawei-ec6106-v1.jpg", "sourceUrl": "https://…" } ] } ],
    "sources": []
  }
}
```

| 顶层字段 | 说明 |
|---|---|
| `schema` / `generatedAt` / `updatedAt` | 版本标识、生成日（与 `cnrtinfos.json` 同日）、品牌库更新日 |
| `note` / `evidenceDoc` / `logoSpec` | 品牌库元信息（原样） |
| `stats` | 品牌目录统计：`brands` / `models` / `carrierModels` / `logos`；与 `detail.stats`（详情库统计）分开 |
| `carriers[]` | 运营商贴牌品牌名（移动高清 / 天翼高清 / 沃家电视 / 广电慧家） |
| `brands[]` | 品牌：`code` `name` `nameEn` `fullName` `type` `carrier` `website` `logo` `logoSource` `status` `evidenceLevel` `evidenceRefs` |
| `models[]` | 品牌目录里的型号：`id` `brand` `model` `series` `cpu` `carriers` `notes` `refs` |
| `carrierModels[]` | 运营商贴牌型号：`id` `carrier` `model` `name` `vendors` `vendorCodes` `notes` `refs` |
| `sources[]` | 品牌目录来源（`id` / `title` / `url`） |
| `detail` | 机型详情库原样内嵌：`schema` / `updatedAt` / `stats` / `brands` / `models` / `sources`；机型字段见 [devices-sources.md](devices-sources.md) |

路径一律相对仓库根：`brands[].logo` → `images/vendors/<code>.png`，
`detail.models[].images[].path` → `images/devices/<model-id>.jpg`。schema 定义在 `dist/schema.json#/definitions/devices`。

## 网站目录（data/websites/websites.json）

2026-12 起随发布物发布为 `dist/websites.json`（schema `cnrtinfos/websites/v1`，由 `scripts/build.py` 生成）：

```json
{
  "schema": "cnrtinfos/websites/v1",
  "generatedAt": "2026-12-25",
  "updatedAt": "2026-12-02",
  "note": "…",
  "licenseNote": "…",
  "stats": { "sites": 88, "withLogo": 88, "types": { "audio": 21, "live": 44, "video": 63 } },
  "sites": [
    { "id": "bilibili", "name": "哔哩哔哩", "domain": "bilibili.com",
      "url": "https://www.bilibili.com/", "types": ["video", "live"],
      "logo": "images/websites/bilibili.svg", "logoFormat": "svg",
      "ownership": "private" }
  ]
}
```

| 字段 | 说明 |
|---|---|
| `schema` / `generatedAt` / `updatedAt` | 版本标识、生成日（与 `cnrtinfos.json` 同日）、目录更新日 |
| `note` / `licenseNote` | 版权与许可证口径说明（原样） |
| `stats` | `sites` 站点数、`withLogo` 有图标站点数、`types` 各类型站点数 |
| `sites[].id` / `name` / `domain` / `url` | 站点标识、名称、主域名、首页 |
| `sites[].types` | `video` / `audio` / `live` 的组合 |
| `sites[].logo` / `logoFormat` / `logoWidth` / `logoHeight` / `logoSource` / `logoNote` | 图标路径（相对仓库根）、格式与尺寸、下载来源 |
| `sites[].company` / `description` / `ownership` / `ownershipNote` / `networkLicense` | 公司、简介、所有制与网络视听持证信息；字段口径见 [websites.md](websites.md) |

图标路径相对仓库根（`images/websites/<id>.<ext>`），嵌入时与 `dist/` 同级取文件；schema 定义在
`dist/schema.json#/definitions/websites`，`scripts/validate.py` 校验 `id` / `domain` 唯一、图标存在且后缀与 `logoFormat` 一致。

## 产物与真源

`dist/` 下的全部文件都是**产物**：`scripts/build.py` 产出全量 / 精简 / Schema，以及 2026-12 新增的
`devices.json` / `websites.json`；`scripts/build_web.py` 从 `web/` 源文件与 `images/` 素材产出分媒体数据、台标索引与 CSS / JS。
改数据请改 `data/channels/`、`data/devices/`、`data/websites/` 下的真源文件，然后：

```bash
python scripts/build.py                 # 重建全量 dist
python scripts/build_web.py             # 重建分媒体与 Web 资源
python scripts/build.py --check         # 只比对，CI 会跑
python scripts/build_web.py --check     # 只比对，CI 会跑
```
