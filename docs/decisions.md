# 口径与决策

> 记录影响数据语义的取舍：收录范围、来源优先级、字段口径。按主题排列；各项的细节规则在对应专题文档里，这里只写结论与理由。

## 1. 权威口径

- 中国的播出机构、频道频率、网络视听持证都是行政许可事项。凡广电总局已公布的数据一律以总局为**最终依据**；台站官网、省局公示、百科、聚合站、社区库只能在总局未覆盖的字段上补位，不得推翻总局数据。来源分级见 [sources.md](sources.md)。
- **总局名录里没有的频道不补。** 第三方名录（如广播迷）只用来发现缺口和提供别名线索，不据此新增频道。
- 总局《经批准可使用频率频道表》自 2016-09-30 后无新版，作为频率**基线**沿用；基线之后的增量按「当期口径优先」，从台站官网、省局公示补，`updatedAt` 记公告里的时间而不是抓取时间。
- `source` 不要求每条都能在线访问：总局旧发布页下线后仍保留原 URL，对应原表在仓库内有 sha256 归档。

## 2. 广播频率

- **存量保留**：来源层级低不构成下架理由。已入库的频率原样保留，只标注 `sourceTier`；只有出现层级 1/2 且带公告日期的来源时才替换，并同步改 `source` / `updatedAt` / `sourceTier`。
- **补缺口径**：优先补齐、来源层级不限，但数值必须正确——只取来源确实载有的记录，不推测、不类比、不换算凑数、不编造数值与 URL；确实找不到正确值才留空。层级 3 或无日期的记录 `note` 标「未核实」，并登记 `data/channels/candidates/frequency-need-verify.tsv`。
- 总局频率表里同一「波段 × 地级市」有多座发射台时，保留功率最大的一座，发射台名与功率记入 `note`。
- 江苏省频道以江苏省广电局《在播调频/中波广播频率名录》（表内更新 2024-05-20）为准，替换总局 2016 表数据。

## 3. 台标

- 台标缺口**允许长期空缺**，不追求清零：市/县级台多数没有公开台标，付费频道素材少。只在遇到官方微博/公众号头像、台站官网素材时顺带补。缺口构成见 [logo-spec.md](logo-spec.md)「缺口边界」。
- **广播频道不得共用电视台标。**
- **同台多频道共用一张台标是允许的**（含广播与电视）。逐组登记在 `data/channels/logo-shared.tsv`（台号组 + 原因），`validate.py` 对已登记的组不再报内容重复；跨台误用（如外省台标）仍要换掉。
- 不收聚合站占位图、平台默认头像、海报、节目宣传图；缺图就是缺图，不生成占位文件。
- 官方 SVG 直接入 `raw/<台号>.svg` 并优先于 PNG；官方缺失时采用清晰、无水印、来源可核实的图，`refs.logoSource` 逐条记录；找不到可核实来源就留空，不猜 URL。
- 来源回填的判定：与 raw 图逐像素比对，`mae ≤ 3` 且 `ncc ≥ 0.99` 视为同一张图，可把该页面记为 `logoSource`（`sourceTier=3`）。蜻蜓FM 等大型商业平台可作来源。
- 抠图 / 去背景由人工执行（TODO L5-01）；`refine/`、`final/`、`x256/` 依赖人工定稿的 refine 图。

## 4. 港澳台与境外

- 港澳台只收官方持牌的电视台 / 广播机构及媒体集团：香港 40、澳门 12、台湾 72，共 124 条；台湾广播只收官方 / 公营 10 家，民营 / 社区电台不收。来源见 [hmt-sources.md](hmt-sources.md)。
- 港澳台台号恒 10 位（`710000` / `810000` / `820000`），不设 800（购物）/ 900（付费）段；同一 `(区划, 类型)` 内按 `group` 名称排序、同组连续编号。
- 凤凰卫视香港台按运营方「鳳凰衛視有限公司」分组；澳门「澳門-Macau 96」按卫星频道计入电视。
- **不收录境外频道**（不设 11 位台号）。名录快照里的 `tvOverseas[]` 只是总局原表留档，不参与台号分配。

## 5. 频道记录与 ID

- `id` 为域名式小写串且永不变。早期占位 id 已一次性规范化，旧→新映射在 `data/channels/id-migration.tsv`；已对外发布但不符合生成规则的 id 固定在 `id-pinned.txt`。
- 总局名录把 4K/8K 合并列为一条，本库按官方呼号拆出独立的「CCTV-8K 超高清」。
- 付费频道的 `license` 为字符串 `paid`，表示「付费频道没有公共持证号」，不是缺失值。
- 台号随区划调整而变时写迁移表 `number-migration.tsv`；`number` 只用于排序与索引，外部引用一律用 `id`。
- 国标码 `refs.nrtaCode`（GY/T 418-2024 附录 A）与台号同为 10 位数字但语义不同，不得混用。规则详见 [id-spec.md](id-spec.md)。

## 6. 法规与标准

- 只收**用户端**相关文件：服务商对用户的服务、用户端设备、播出 / 频段、用户监督、公共服务。内容制作、内容管理、广告、未成年人、纯机构 / 准入类不收。
- 主库 17 份进发布物与审核台；边界 6 + 法务 21 份放 `data/regulations/_reference/` 作参考，不进主库。
- 文件名只用文号，不带标题；被修订或废止的旧版不收，现行文本以修订附件为准（总局令 8 / 9 / 10 号的 PDF 附件是修改后的合并全文）。
- 行业技术标准只收与用户端直接相关的 GY/T 376 / 381 / 428，其余不批量收录。

## 7. 不收录的内容

- 直播源、播放地址、m3u / m3u8、鉴权信息（仓库红线）。
- EPG 节目单：不是本项目的关注点。
- 抓取工具、破解手段。

## 8. 设备库

- `releaseDate`（发布 / 上市年份）与 `productionPeriod`（量产 / 销售周期）是两个独立字段，不记统一的「生产日期」。
- 规格必须有来源，证据等级：A 官网、B 集采公告或拆机帖、C 单一弱来源；详见 [devices-sources.md](devices-sources.md)。

## 9. 产物兼容承诺

`dist/` 与 `images/` 已被三个下游直接读取：cnepg（`dist/cnrtinfos.json` 与 `min/`）、
cnstream（Release 包作离线锚点）、doplayer（静态嵌入 `dist/` + `images/` + `scripts/validate.py`）。
因此发布物按下面的规则维护，**只增不改**：

1. **同一 schema 版本内只增字段，不改、不删。** `cnrtinfos/v1`、`cnrtinfos/channel-set/v1`、
   `cnrtinfos/logos/v1`、`cnrtinfos/devices/v1`、`cnrtinfos/devices/models/v1`、
   `cnrtinfos/websites/v1` 都按版本号承诺；新增字段可以直接加，语义变化必须换新字段。
2. **破坏性变更升 schema 版本**（`…/v2`），并在新版本发布后**保留上一版本一个发布周期**
   （上一个日期标签里的旧文件继续可用），旧版本文件至少保留到下一版发布。
3. **`dist/` 的文件名与路径稳定**；新增产物只加文件（如 2026-12 新增 `devices.json`、`websites.json`），
   不改既有文件名。CDN **日期标签不可变**，构建链路一律用日期标签（cnepg `collector/anchor.py` 已依赖）；
   `latest` 是可移动别名，不用于锁定版本。
4. **`dist/` 与 `images/` 必须同级。** 样式表与索引里的资源路径是相对 `dist/` 的 `../images/…`；
   只复制 `dist/` 而不带 `images/` 时台标与图标会回落到占位图。

产物可用性以 `scripts/validate.py` 的退出码为准（0 = 可用；只读、不联网、不写盘）；
逐文件校验和与最小嵌入清单见 Release 说明与 `EMBED-MANIFEST.txt`。脚本契约见 [scripts.md](scripts.md)。
嵌入目录（只有 `dist/` + `images/` + `scripts/`、没有 `data/`）里运行时会自动进入仅产物模式，
跳过真源一致性检查，只校验产物自身。

## 10. 补充频道的收录口径（2026-12 起）

2026-12 并入 cnstream 对齐出的 1,841 条补充频道时，§1「总局名录里没有的频道不补」被显式放宽。放宽后的口径对**补充批次**生效，按两条腿判定：

| 腿 | 判定 | 依据 |
|---|---|---|
| **L1 机构在册** | 所属播出机构在总局名录里 | 县级 `county.xlsx`、地市/省级 `prefecture.xlsx`、付费 `paid.xlsx` |
| **L2 源清单多源一致** | ≥2 个独立源清单出现同一频道 | 补充表的 `来源` 列 |

- **证据分级落字段**：`refs.evidenceTier` 记 `A`（两腿都成立）/ `B`（仅 L1）/ `C`（仅 L2）/ `D`（两腿皆无），`refs.evidenceBasis` 写中文依据（`机构在册 + 源清单多源一致` / `仅机构在册` / `仅源清单线索`）。`refs.evidence` 已被既有记录用作证据原文，不得复用。
- **允许无 L1 的批次**：付费频道（《付费频道名录》查不到开办主体）与港澳台（总局名录本就不覆盖）以 `source-list-only` 入库，`refs.note` 说明缺口径；这类记录**不得**被当成持牌依据。
- **频道名不视为已核**：L1 只证明机构在册，不证明该频道名存在；县级名录无「节目设置」列，这一点必须写清。
- **不赋国标码**：补充行只有机构级依据、没有总局「节目设置」条目，`gen_nrta_code.py` 对带 `refs.evidenceTier` 的记录直接跳过，避免与既有 924 条已赋码频道抢编号。
- **编号与 ID**：补充行按 [id-spec.md](id-spec.md) 重新定台号（普通段顺延、付费走 900、港澳台按省分块），id 由 `gen_ids.py` 按剩余候选生成；增行会改变重放顺序，冲突项写入 `data/channels/id-pinned.txt` 固定，**既有 id 永不改**。
- **来源留痕**：`refs.institution`（总局机构名）、`refs.nrtaLicense`（机构许可证号）、`refs.sourceLists`（源清单条数）、`refs.sourceName`（规范化前的原名）、`refs.logoCandidate`（台标线索 URL）。
- **台标**：补充批次的源清单台标**直接下载入库**（例外于 candidates.md 的「回源重取」），条件为「原样下载 + 校验真图片 + 内容宽 ≥100px」；`refs.logoSource` 记原 URL、`logoSourceTier = 3`、`logoCheck` 记格式与画布。
- **台标偏小的破例（2026-12-08 维护者决定）**：内容宽 60–99px 的 60 张也一并收录，`refs.logoCheck` 明确标注「低于 100px 门槛、待换源」；`logo-spec` 的 ≥100px 门槛仍然有效，后续新增不得援引此例。
- **别名**：源清单的 `原名`（含逗号分隔的多种写法）作为 `curated` 别名写入 `aliases.curated.tsv`，无公开 URL 时来源列留空、`note` 注明「cnstream 源清单原名」，原文同时留在 `refs.sourceName`；与兄弟频道撞名的别名由 `gen_aliases.py` 跳过并报冲突。
- 后续新增频道仍先按 §1 走；确需放宽时在此追加小节，不要只改数据不改口径。

## 11. 境内 IPTV 与专有频道名录（2026-12-24）

- 新建 `data/iptv/` 名录，收录**不在广电总局名录里**、由 IPTV / 互动电视 / 有线网络专有轮播、融媒体中心自办、或移动电视播出的频道；频道记录仍在 `channels.json`，以 `refs.iptv`（`kind` / `operator`）标记。总局批准的频道不进，包括历史版本《付费频道名录》在册的（游戏风云、魅力音乐、生活时尚）。
- 运营方与播出方式来自源清单与公开页面；台标证据记 `refs.logoSourceEvidence`（实拍帧号与日期）。
- 900 段的 `category=paid` 是号段约束（`validate.py` 规定 900 段只能是 paid / shopping），真实属性以 `refs.iptv.kind` 为准。
- 付费频道区划按开办主体：省台开办的迁到该省 900 段并写 `number-migration.tsv`，`id` 不变；已停播的标 `status=closed` 并记 `refs.closedAt` / `closedEvidence` / `closedSource`。历史名录的许可证号记 `refs.paidLicense`。
- 同一频道的错名 / 旧名并入既有记录，旧名写入 `aliases.curated.tsv` 留别名，不留重复记录。
- 专用频道（如卫星数字专用频道）不是付费频道，移出 900 段，按 `refs.specialChannel` 说明。
- 沿革事件（更名 / 停播 / 合并）一律登记 `data/channels/history.json`。
- 本批变动逐条（台号 / id / 图片 / 下游影响）见 [changes-20261224.md](changes-20261224.md)。
- `validate.py` 的红线扫描跳过 `tmp/`（`.gitignore` 排除的采集缓存，不入库）。

### 11.1 第二批：IPTV 轮播频道台标（2026-12-24 晚）

- **台号**：名录内频道的三位编号 `001`–`999` 全部可用，不分普通 / 800 购物 / 900 付费段；`validate.py` 对带 `refs.iptv` 的记录跳过号段校验。既有记录台号不动，已腾出的旧号不复用。
- **id**：新频道用「品牌-拼音首字母」（`newtv-dzdy.cn` / `ihot-adj.cn` / `cibn-jlp.cn` / `bjiptv-tyl.cn`），逐条写进 `id-pinned.txt` 固定。既有 id 不改。
- **名称不含分辨率**：HD / 4K / 超清等写法不进取名，带分辨率的写法进别名（`NewTV动作电影` 的别名 `NewTV HD 动作电影`）；`gen_aliases.py` 对「名称不带、别名带分辨率」的 curated 别名不再按冗余跳过。既有名称不改。
- **证据**：官方渠道查不到这些轮播频道的名录（2026-12-24 逐入口检索官网、官方号、总局与省局公示、运营商官方页、政府采购文件），运营主体可查实。记录里 `refs.iptv.operator` 填官方查实的主体，`refs.operatorSource` / `refs.operatorQuote` 留一手依据；频道名以台标为准，`refs.sourceListRefs` 列源清单，`evidenceTier` 按源清单条数取 C / D，`refs.note` 写明无官方名录。
- 同一品牌的两张同名台标（「CIBN HD 纪录片」与「CIBN 纪录片」）算一条，用 HD 台标。
- 既有记录里台标品牌与记录不符的（古装剧场、经典剧场、江苏移动4K影视频道、动作影院、留学世界）**暂不处理**，待维护者另行决定。
- 本批变动逐条见 [changes-20261224-iptv-logos.md](changes-20261224-iptv-logos.md)。
- **运营方与检索留痕入库**：运营方与关联主体逐条记在 `data/iptv/operators.tsv`（主体、角色、官网、一手依据 URL、原文摘录、层级、核验日期），汇总说明见 [iptv-sources.md](iptv-sources.md)，四份检索原件归档在 `data/iptv/research/20261224/`。运营方是后续核对频道归属的依据，未核的运营方标「未核」，不猜。

### 11.2 第三批：cnstream 台标 / 锚点缺口（2026-12-25）

- **范围**：只处理 cnstream v0.3.2 电视播放列表里没有台标的 10 条；广播播放列表「伴音」组不处理（维护者决定）。
- **新增锚点 3 条**：`0000000087` CGTN Global Biz、`0000000088` China en Vivo、`0000000997` NewTV黑莓动画。两条 FAST 频道不在总局名录里，也不属于境内 IPTV 名录，按中央普通频道收录；`refs.evidenceBasis` 记「运营方新闻稿 + 源清单」，`refs.operatorSource` / `refs.operatorQuote` 留一手依据。NewTV黑莓动画的名称用 NewTV 前缀（维护者决定，台标图内无 NewTV），沿用 NewTV 系列的「仅源清单线索」。
- **补台标 6 张**：流内抓帧裁切 3 张（河北文旅体育、邢台城市生活、松原生活），聚合站 3 张（徐州影视文旅、句容生活、茌平综合）；官方台标查无的在 `refs.logoSourceEvidence` 写明查无。
- **小图破例**：松原生活频道台标内容宽 92px，低于 100px 门槛，`refs.logoCheck` 标注破例收录、待换源。
- **复核更正（2026-12-25）**：`NewTV金牌综艺` 已有锚点 `0000000944`（2026-12-24 入库，IPTV 轮播，已有台标）；「X剧场」是腾讯视频剧集厂牌，不是频道，不建锚点。该条在 cnstream 侧只是漏映射（12-16 审计早于锚点入库），已补 `stream_channel`。详见 [changes-20261225-newtv-jpzy-correction.md](changes-20261225-newtv-jpzy-correction.md)。
- 逐条变动与一手依据见 [changes-20261225-cnstream-logogap.md](changes-20261225-cnstream-logogap.md)；检索原件 `data/iptv/research/20261225/R1-newtv-heimei.md`。

## 12. 广播无锚点复核与补锚点（2026-12-25）

- 2026-12-25 维护者口径：**总局批准的广播频道**（《地级以上广播电视播出机构及频道频率名录》广播节目单列名）与**地方实际存在的广播频道**归同一类（广播频道）；**网络电台**单独一类，不进 `channels.json`。
- 对 `tmp/cnstream-radio-logogap-20261225/radio-no-anchor.tsv` 的 187 个无锚点清单名逐条复核：没有能对上 2026-11 总局名录广播节目单的；补 32 条广播频道锚点：31 条「地方实际存在」（27 条 `evidenceTier=B` 仅机构在册，4 条 `D` 仅源清单线索）+ 1 条行业台（`长江水上安全信息台·长江之声`，按维护者口径归中央，`0000001035`）。
- `烟台经典音乐广播` 原 12-19 审计建议归 `ytyygb.cn`（烟台音乐广播）有误：前者 FM94.8、后者 FM105.9，是同城两个频道 → 按新锚点 `3706001006` 收录。
- 2026-12-25 查证：`青岛FM9.26` = `3700001013` 青岛西海岸综合广播（FM92.6）→ 不是新锚点，已在 `aliases.curated.tsv` 补别名；`长江水上安全信息台·长江之声` = 交通运输部长江航务管理局成立的行业公益广播电台（非广电播出机构）→ 按 2026-12-25 维护者指示归属中央，补 0000001035。
- **网络电台**单独一类：`data/channels/candidates/radio-network.tsv`（16 条，未审计复核后判为网络电台，已逐条查来源），不进 `channels.json`。
- 逐条见 [changes-20261225-radio-anchor.md](changes-20261225-radio-anchor.md)。

## 13. 网络电台分类（2026-12-25）

- 按维护者 2026-12-25 指示：网络电台与 `data/iptv/` 分类同样，单独一套锚点 —— 新建 `data/network-radio/` 名录（`channels.tsv` + `README.md`），频道记录仍在 `channels.json`，以 `refs.networkRadio = {kind: "网络电台"}` 标记。
- 本批 16 条网络电台清单名（`data/channels/candidates/radio-network.tsv`）归并为 14 个锚点，台号 `0000001036`–`0000001049`（中央普通段）、`level=central`、`region.gb=000000`；id 写进 `id-pinned.txt`。网络电台单独一类，不与总局批准 / 地方实际存在的广播频道混计。

## 14. 广播台标第一批（2026-12-25）

- 只处理 540 个有锚点缺台标频道里带 `logoCandidate`/`logoSource` 线索的 79 个：下载即成功 26 个，逐张用本地 qwen4:35b-a3b 读图 + 内容宽≥100px 门槛复核，accept 15、同台共用 3（登记 logo-shared）、reject 电视台标 6、reject 小图 2，其余 53 个下载未成（Cloudflare 403 等）待后续。
- 18 张入 `images/channels/raw/<台号>.png`，x256/雪碧图重建；`refs.logoSource` / `logoSourceTier=3` / `logoSourceEvidence` / `logoCheck` 逐条写。台标 raw 1,979→1,997（广播 714→732）。
- 逐条见 [changes-20261225-radio-logo-batch1.md](changes-20261225-radio-logo-batch1.md)。

## 15. 广播台标第二、三批（2026-12-25）

- 第一批后 53 个候选被 Cloudflare（radio.0472.org）拦，ego 浏览器 Turnstile 点不过 → 改 fanmingming/live radio 库精确匹配 17（16 accept、1 拒）及蜻蜓FM 台站封面 18 个 id → 14 accept、3 拒（宣传卡/照片横幅/张冠李戴），另 6300001005 青海新闻综合广播青海之声 用 fanmingming 同名 1 张。
- 台标 raw 1,997→2,028（广播 732→763），无台标 2,544→2,513，覆盖率 43.98%→44.66%。
- 逐条见 [changes-20261225-radio-logo-batch2-3.md](changes-20261225-radio-logo-batch2-3.md)。

## 16. 广播台标第四、五、六批（2026-12-25）

- 18 个 pending 再补 6 张：崂山广播、菏泽音乐广播、河南影视广播（yunfm / 河南广播网 台站页封面）、AI潮流音乐台（蜻蜓FM 15318300 封面）、河北经济广播（官网栏目头图裁切）、黑龙江朝语广播（zuiai 台站图裁切）。台标 raw 2,028→2,034（广播 763→769），无台标 2,513→2,507。
- 另：内江交通广播 2026-09-28 停播（公告 09-22）应改 closed；青岛音体广播 与 青岛音乐体育广播 同频 91.5 疑重复；黑龙江朝语广播、河北经济广播 有候选图但有水印 / 需裁切。
- 剩余 12 个 pending：内江交通广播应改 closed、青岛音体广播疑与青岛音乐体育广播重复；其余 9 个暂无公开台标。
- 逐条见 [changes-20261225-radio-logo-batch4-6.md](changes-20261225-radio-logo-batch4-6.md)。

## 17. 内江交通广播停播 / 青岛音体广播并库（2026-12-25）

- 内江交通广播（5110001002）：内江市融媒体中心 2026-09-22 公告，FM102.7 2026-09-28 0 时停播、节目并入 FM93.4 内江综合广播；`status=closed`，`refs.closedAt=2026-09-28`，`history.json` 新增 close 事件。
- 青岛音体广播（3700001017）：与 3702001004 青岛音乐体育广播同为 FM91.5、同许可证 3315003，按 2026-12-25 维护者决定并入；旧记录删除、名称入别名，`id-migration.tsv` / `number-migration.tsv` 留迁移，`history.json` 新增 merge 事件。
- 频道 4,541→4,540；广播 1,805→1,804；在播/停播 4,531/10→4,529/11；频率 1,309/3,021→1,308/3,020。
- 逐条见 [changes-20261225-njtgb-close-qdytgb-merge.md](changes-20261225-njtgb-close-qdytgb-merge.md)。

## 18. 广播台标第七批（radio.0472.org，2026-12-25）

- 维护者手动通过 Cloudflare 验证后，用 ego 浏览器逐个打开 radio.0472.org 的 `?id=<id>&logo`，走 `ytmedia.radio.cn` 重定向取 9 张台标：海城综合广播、靖江广播、平湖交通生活广播、平潭综合广播、宁德交通旅游广播、河南信息广播、湖南金鹰广播、成都潮台、新疆柯尔克孜语综合广播。台标 raw 2,034→2,043（广播 769→778），无台标 2,506→2,497，覆盖率 44.80%→45.00%。
- 仍缺 `3306001004 绍兴之声`（fanmingming 404、官网/聚合站均无可核实图），留 pending。
- 逐条见 [changes-20261225-radio-logo-batch7.md](changes-20261225-radio-logo-batch7.md)。

## 19. 广播台标第八批 / 清单清零（2026-12-25）

- 最后一个 `3306001004 绍兴之声` 用蜻蜓FM 频道 5052（FM93.6 绍兴综合广播，同频 93.6）封面补齐，图内「绍兴之声 FM93.6」。台标 raw 2,043→2,044（广播 778→779），无台标 2,497→2,496，覆盖率 45.00%→45.02%。
- `radio-logo-review-20261225.tsv` 的 pending 清零（79 条候选全部有结论：accept 62 / 同台共用 3 / 拒 12 / merged 1 / closed 1）。
- 逐条见 [changes-20261225-radio-logo-batch8.md](changes-20261225-radio-logo-batch8.md)。

## 20. 审核台机检状态与源表漂移（2026-12-25）

- **审核台状态拆分**：`approved` 只表示人工核验通过；生成器对「有来源 URL 的频率 / 满足尺寸与透明条件且来源可写的台标」标记为 `auto`（机检通过，非人工）。`auto` 单列、不进入人工完成率。`state.json` 不写 `auto`，人工提交仍只写 approved / todo / replace / doubt。
- **频率源表孤儿行清理**：`frequencies.tsv` 删除了 23 行孤儿 / 迁移前重复台号（如 `4100001005`、`5100001008`、`5100001019`、`3100001015` 等）；这些行对应的频率已存在于当前频道记录，删除不减少发布频率。清理后 `gen_frequencies.py --check` 从 23 行孤儿错误降为 0。
- **已知漂移基线**：`data/channels/candidates/frequency-tsv-drift.tsv` 已逐条核对清零（表头保留）。原 62 个不一致频道中：38 条 tsv-only 频率补入 `channels.json`，31 条 json-more 频率补入 `frequencies.tsv`，1 条来源差异按多源合并；CI 新增差异会失败。
- **NRTA 统计列差异**：`data/cnnrta/count-exceptions.tsv` 登记安徽宿州广播电视台「原表统计广播 3、节目列只列 2」的差异；`gen_cnnrta.py --check` 对未登记差异失败，原始 xlsx 不改。
- **频率弱来源清单**：`frequency-need-verify.tsv` 改由 `scripts/gen_frequency_verify.py` 从 `channels.json` 现算，当前 430 行（413 个层级 3 + 17 个层级 2 缺日期）；不再手工维护。
- **流地址红线**：`4104821001` 原 `refs.frequencySources` 含 `cnTV1_ALL.m3u8`，已替换为映象网 2017-08-21 文章（汝州人民广播电台 FM99.8 改版开播）；`validate.py` 的流地址正则补上引号和查询串，并跳过 `__pycache__`，避免把播放列表地址或本地字节码误放行/误报。

## 21. 子代理数据收集第一轮（2026-12-25）

- **缺失频率**：`freq-missing` 产出 68 条候选 / 27 个频道；父级采纳 64 条 high / 23 个频道，来源为台湾 NER、警察广播电台、讲客、汉声、香港新城 / 商台、江苏广电局 2024 名录；4 条 medium 未采纳。频率总数为 3,058→3,122，覆盖 1,325→1,348 个频道，无频率 479→456。
- **电视台标**：`logo-tv` 产出 17 条候选；父级采纳 9 条 high（合肥 5 / 石家庄 4，官方站点头图/机构台标，同台共用），新增 2 组 `logo-shared.tsv`；4 条 low/uncertain、4 条 rejected 未采纳。
- **广播台标**：`logo-radio-2` 下载并检查 53 张，父级采纳 30 条 high（fanmingming/live radio 镜像，真 PNG、内容宽达标、OCR 未见 TV 字样）；4 张与现有 raw 字节相同，按同台共用登记 4 组 `logo-shared.tsv`；18 条 medium、3 条 uncertain、2 条 rejected 未采纳。raw 2,044→2,083，缺口 2,496→2,457。
- **未完成**：`freq-weak`（421→430 行弱来源）与 `logo-radio`（1,025 个缺图广播）两个子代理因本会话工具不可用/上下文限制失败，未产出候选；本轮未把它们的失败计入数据，后续需换执行方式重试。
