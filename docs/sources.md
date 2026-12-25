# 数据来源

## 源优先级：总局数据是最终依据

中国的广播电视播出机构设立、频道频率指配、付费频道 / 教育电视台 / 移动数字电视 / 县级机构开办、
以及《信息网络传播视听节目许可证》，**都是行政许可事项**——名录与频率表只由总局对外公布，
商业聚合站与社区 IPTV 库是二手转写，错漏与滞后不可控。因此本仓库的分级是硬的：

| 层级 | 来源 | 能定的字段 | 冲突时 |
|---|---|---|---|
| **1 · 最终依据** | 国家广播电视总局：播出机构名录、经批准可使用频率频道表、网络视听持证机构目录 | 频道名称与机构归属、持证号、级别、频道条数、付费 / 教育 / 移动 / 县级名录、频率、持证资格 | **一律以总局为准** |
| 2 · 补充 | 省级广电局、省通信管理局公示；台站官网 | 总局未覆盖或已过期的频率、机构沿革 | 仅在总局无记录时采用，并标日期 |
| 3 · 参考 | 百科、聚合站、社区 IPTV 库、运营商频道表（如广播迷 guangbomi.com，单独评估见 [guangbomi.md](guangbomi.md)） | 台标、别名、缺口线索；**早期收录、暂无可替代来源的频率** | 不作为新的依据；存量不下架，等更优来源出现时替换 |

落到具体字段见下表与 [data-model.md](data-model.md)；取舍结论见 [decisions.md](decisions.md)。

**存量数据保留原则**：来源层级不足**不构成下架理由**。
在拿不到更好信源的情况下，已入库的数据原样保留、只标注层级（`refs.frequencySourceTier`），
**只有出现更优来源时才替换**——替换时同步改 `source` / `updatedAt` / `sourceTier` 三列。
宁可留一条「来源一般但可考」的数据，也不要把字段清空成空白。

**一处需要说清的例外：频率表停更在 2016-09-30，只能沿用。**
总局《经批准可使用频率频道表》FM / MW 自 2016-09-30 之后**没有更新版本**，它是频率数据的**基线**；
基线之后的变化（新办频率、改频、停播）总局不再以表格形式公布，只能从持证台官网与省局公示里补，补到的按**当期口径优先**。

**频率该从哪个页面拿**已经单独立表：`data/channels/frequency-sources.tsv`（各省栏目页 + 实测状态 + 栏目里到底有没有频率），
说明见 [frequency-sources.md](frequency-sources.md)。一个关键发现：省广电局栏目基本不含频率，真正公开频率的是省**无委办/工信厅「双公示」**。

| 情形 | 取谁 | 留痕 |
|---|---|---|
| 频道只出现在总局 2016 表里 | 用总局表（基线） | `source` 记旧版页面地址，`frequencies.tsv` 第 8 列 `updatedAt` 记 `2016-09-30` |
| 总局表之外另有当期口径（台站官网 / 省局公示） | **当期口径优先** | `source` 记该公告/页面 URL，`updatedAt` 记**公告里的时间**（不是抓取时间） |
| 两者都有且不一致 | 当期口径优先，冲突记进 [decisions.md](decisions.md) | 同上 |
| 只知道频率、查不到公告日期 | 先写频率、**不写日期** | 列进 `data/channels/candidates/frequency-need-verify.tsv`，不拿抓取时间凑数 |

总局这一版频率表的发布时间，在 `dist/cnrtinfos.json` 的 `sources` 段逐份写明：
`fetchedAt` 记数据覆盖/自述截止日（2016-09-30），`publishedAt` 记总局页面发布日，`url` 记发布页；
频道的 `refs.frequencyUpdatedAt` 记的是**该频道频率来源自身的时间**。

## 频道名录（广电总局，2026-11 版）

八份原始表全部来自国家广播电视总局官网公开政务信息，统一按 `.xlsx` 归档在
`data/cnnrta/raw/2026-11/`（总局下发的 5 份 `.xls` 是 BIFF8 二进制，入库时一次性转成 `.xlsx`，
只换容器、单元格内容不动，转完不留重复副本）；解析产物就是 `data/cnnrta/2026-11.json`
（`scripts/gen_cnnrta.py` 生成），不保留其它中间格式。
每份表的归档文件与原始下载文件双份 sha256、原文件名、发布页、自述日期记在同目录 `manifest.tsv`。
2026-09 版原件仍在 `raw/2026-09/`：季度表只随季更新，FM/MW 与《信息网络传播视听节目许可证》
不随季度发布，本季未重发，解析时沿用 2026-09 归档（快照里记 `carriedFrom`）。

| 文件 | 内容 | 发布页 | 发布 | 表内自述 |
|---|---|---|---|---|
| `prefecture.xlsx` | 地级以上广播电视播出机构及频道频率名录 | [art_4049c9](https://www.nrta.gov.cn/col/col69/art/2026/art_4049c94fbf01469ba65f5350b2820ce2.html) | 2026-12-02 | 截至 2026-11-30 |
| `paid.xlsx` | 付费频道名录 | [art_9b101a](https://www.nrta.gov.cn/col/col70/art/2026/art_9b101a076e40486d9e7a5589a305b07e.html) | 2026-12-02 | 截至 2026-11 |
| `education.xlsx` | 教育电视台及频道名录 | [art_bec053](https://www.nrta.gov.cn/col/col69/art/2026/art_bec053bbf8b4484b94435f148f9179e9.html) | 2026-12-02 | 截至 2026-11-30 |
| `mobile.xlsx` | 移动数字电视频道名录 | [art_4f8d34](https://www.nrta.gov.cn/col/col71/art/2026/art_4f8d34a618cb41899970a9e54cea9d40.html) | 2026-12-02 | 截至 2026-11 |
| `county.xlsx` | 县级广播电视播出机构名录 | [art_4116b1](https://www.nrta.gov.cn/col/col69/art/2026/art_4116b10f8b2e48a9bb8afa62ccc8414e.html) | 2026-12-02 | 截至 2026-11-30 |
| `freq-fm.xlsx` | 经批准可使用频率频道表-FM | 旧版发射频率表页（**已下线**） | 沿用 2026-09 归档 | **2016-09-30** |
| `freq-mw.xlsx` | 经批准可使用频率频道表-MW | 同上 | 沿用 2026-09 归档 | **2016-09-30** |
| `network-license.xlsx` | 《信息网络传播视听节目许可证》持证机构目录 | [art_3569_56268](https://www.nrta.gov.cn/art/2025/7/28/art_3569_56268.html) | 2025-07-28（沿用） | — |

### 两张频率表的年份差异（重要）

FM / MW 两张发射频率表的表头写明「数据更新至**2016年9月30日**」，与其余六份
（截至 2026-11-30）不同代；总局网站现行栏目（col32 / col69 / col70 / col71、网站地图、站内检索）
已无这两张表，历史入口指向旧版《经批准可以使用的无线广播电视发射频率/频道表》
（`211.146.6.56`，现已不可访问）。因此：

- 由这两张表派生的频道频率，在 `channels[].refs` 里同时写 `frequencyUpdatedAt: "2016-09-30"`，
  与 2026 年名录派生的字段区分开；`frequencySources` 记旧版页面地址；
- 只用它填**原本没有任何频率记录**的频道（不覆盖 `cnr.cn`、百科等既有来源）；
- 发射台名与功率留在 `data/channels/frequencies.tsv` 的 `note` 列，供人工复核，不进 dist。

### 快照与原件的关系

| 路径 | 是什么 |
|---|---|
| `data/cnnrta/raw/2026-11/*.xlsx` | 本季原始表 5 份：总局下发的 4 份 `.xls` 入库时转为 `.xlsx`，`county` 原生 `.xlsx` 原样 |
| `data/cnnrta/raw/2026-11/manifest.tsv` | 逐份：归档文件 sha256 / 字节数 / **原下载文件名与格式** / **原始文件 sha256** / 发布页 / 自述日期 |
| `data/cnnrta/2026-11.json` | 解析产物（唯一中间格式）：`prefecture` / `education` / `paid` / `mobile` / `county` / `fm` / `mw` / `networkLicense`；`carriedFrom` 记沿用的月份 |

总局名录为公开政务信息，版权归原发布机关，本仓库仅作收录与格式整理。

央级频道、付费频道归属、分类与别名另有人工修订，已并入 `data/channels/channels.json`。

## 频道别名

| 来源 | 内容 | 留痕 |
|---|---|---|
| 名称规则派生 | 后缀形态等价（新闻综合→综合、去掉「广播」后缀等） | `scripts/gen_aliases.py`，`refs.aliasSource=derived` |
| 网络 / 人工 | 省级频道官方简称、曾用名 | `data/channels/aliases.curated.tsv`，逐条 URL 记入 `refs.aliasRefs`；主要来源为百度百科播出机构条目 |

派生别名是「名称规则」而非「外部证据」，因此用 `aliasSource` 与 `curated` 区分；网络别名逐条留 URL，便于复核。

## 境内 IPTV 与专有频道

| 来源 | 内容 | 留痕 |
|---|---|---|
| 源清单 + 实拍台标（cnstream 抓帧） | IPTV 专有 / 轮播、互动电视、有线专有轮播、融媒体中心自办、移动电视 | `data/iptv/channels.tsv`，逐条 `refs.iptv`（`kind` / `operator`）；台标证据记 `refs.logoSourceEvidence` |

这些频道不在广电总局名录里，运营方与播出方式来自源清单与公开页面。总局批准的频道不进这个名录，包括历史版本《付费频道名录》在册的（如游戏风云、魅力音乐、生活时尚）。

2026-12-24 起，运营主体逐条留一手依据（`refs.operatorSource` / `refs.operatorQuote`，取自运营方官网、播控平台官网或政府采购文件）；
轮播频道名录在官方渠道查不到，频道名以台标为准，源清单 URL 记在 `refs.sourceListRefs`。
运营方名录与检索留痕见 [iptv-sources.md](iptv-sources.md) 与 `data/iptv/operators.tsv`。

## 广播频率

| 来源 | 内容 | 留痕 |
|---|---|---|
| 央广网各频率「全国收听 / 节目时间表」 | 中国之声、民族之声、文艺之声、藏语广播等央级频率 | `frequencies.tsv` 的 `source` 列，如 `http://www.cnr.cn/china/lingt/st/` |
| 百度百科各频率条目「收听频率」表 | 经济之声、音乐之声、经典音乐广播、台海之声、神州之声、粤港澳大湾区之声、老年之声、维吾尔语广播、哈萨克语广播、香港之声、中国交通广播、乡村之声、环球资讯广播、英语资讯广播、南海之声 | 同上，逐条 URL 记入 `data/channels/frequencies.tsv` |
| 总局《经批准可使用频率频道表》FM / MW（**表内更新至 2016-09-30**） | 全国调频 / 中波发射台、频率、功率、节目；**只填原本没有频率记录的频道** | 逐条写入 `frequencies.tsv`，`source` 记旧版页面地址，`note` 记发射台与功率；频道侧另记 `refs.frequencyUpdatedAt` |
| 省/市广电局、省通信管理局（无线电管理局）无线电台（站）设置使用许可公示 | 省级、市级广播频率（待补）；含台站名称、频率、功率等许可信息 | 后续逐条记录 |

## 台标

按来源类别记录（逐张 URL 见频道记录的 `channels[].refs.logoSource`）：

| 类别 | 说明 |
|---|---|
| `nrta` / 官网 | 播出机构官网 |
| `encyclopedia` | 百度百科、维基百科 |
| `aggregator` | 蜻蜓 FM、喜马拉雅、电视眼等聚合站 |
| `community` | 开源台标库（CCSH/IPTV、Alisban/iptv、Guovin/iptv-api 等） |
| `manual` | 人工提供 |

台标版权归各播出机构，本仓库仅收集与格式整理，收到权利人通知即删除。

## 运营商与设备

| 内容 | 来源 |
|---|---|
| 运营商品牌标识 | 项目内已有素材（移动/电信/联通），广电待补 |
| 设备品牌 LOGO | 厂商官网品牌页（华为/中兴/烽火/天邑/数码视讯/长虹/康佳）、品牌素材站与企业信息平台（创维/九联/兆能/朝歌/九州/同洲）；逐张地址见 `data/devices/brands.json` 的 `brands[].logoSource` |
| 设备型号与运营商 | 公开资料汇编：ZNDS 论坛、CSDN、京东商品页等；逐条 `refs` 见 `data/devices/brands.json` |

设备库 v2 收录 24 个品牌（21 厂商 + 3 运营商品牌）、63 个厂商型号与 2 个运营商贴牌型号（魔百和 M301H/CM201-2，代工尾缀 CW/JL/ZN/ZG/SM/CH）。LOGO 存 `images/vendors/`，均为真 PNG，宽度 ≥100px。逐品牌证据见 [docs/devices-sources.md](devices-sources.md)。

## 网站目录

| 内容 | 来源 |
|---|---|
| 网站图标 | LogosFind / LogoHub / Worldvectorlogo SVG、各网站官网页眉 / Apple App Store 高清图标；许可证补充站点按 `docs/websites-license.md` 的运营品牌核对；逐条 URL 记在 `data/websites/websites.json` 的 `logoSource` |
| 网站名称 / 域名 / 公司 / 简介 | 网站公开首页与公司信息页，逐条整理进 `data/websites/websites.json` |

网站图标与商标版权归各网站及公司所有，仅作目录识别与链接展示；权利人提出异议即删除。目录字段与收录范围见 [websites.md](websites.md)。

## 台标来源（机器可读）

台标来源不再单独维护清单文件，逐条记在频道记录里：

```json
{"number": "0000000001", "refs": {"logoSource": "https://raw.githubusercontent.com/CCSH/IPTV/main/logo/-CCTV1.png"}}
```

- `refs.logoSource`：该台标的原始下载地址（可追溯，不参与渲染）；没有留痕的留空，不猜测；
- 目录与命名约定见 [structure.md](structure.md)，台标规格见 [logo-spec.md](logo-spec.md)。

现状：1,248 张台标中 **1,032 张带 `refs.logoSource`**；其余 216 张来自早期未留痕的人工收录，后续补。


## 候选池

社区 IPTV 仓库派生的候选线索（别名、台标缺口、港澳台与地方台名单）放在 `data/channels/candidates/`，
只用于发现缺口，须回官方源核验后才入库；来源、列出说明与使用纪律见 [candidates.md](candidates.md)。

## 更新与可信度

- 名录快照按月保存，文件名即月份；原件连同 sha256 按月份归档在 `data/cnnrta/raw/<月>/`；
- 每条频道记录带 `refs` 指回来源（`nrta` 记快照月份，`nrtaLicense` / `nrtaLevel` / `nrtaProgram` 记名录原文）；
- 别名分 `derived`（规则派生）/ `curated`（网络或人工，逐条带 URL），不把两者混为「已验证」；
- 频率来源跨年度时用 `refs.frequencyUpdatedAt` 标出源表日期；
- 无来源的字段一律留空，不猜测。

### 最近一次来源更新

| 日期 | 动作 |
|---|---|
| 2026-12-02 | 总局 2026-09 版八份表（含两张 2016 版发射频率表）留档入库、快照重新解析；频道、播出机构、广播频率、网站持证标记同步刷新 |
| 2026-12-03 | 总局 2026-11 版季度表（地级以上 / 县级 / 教育台 / 付费 / 移动电视 5 份）留档入库、快照重新解析；播出机构表随快照重建；FM/MW 与网络视听许可证沿用 2026-09 归档 |
