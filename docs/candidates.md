# 候选池（data/channels/candidates/）

> 这里是**候选线索**，不是频道数据：不参与构建、不进 `dist`、不进任何统计。
> 本文件里标「当时」的数字记录的是那一次批处理的结果；**当前规模以 `python scripts/doc_stats.py` 为准**。
> 每条候选都必须回到官方源（广电总局/省局/台官网/播出机构公告）核验后才能转成正式记录。

## 一、来源与快照

对四个直播源聚合仓库的调研只提取**频道名、名录线索、台标直链**三类副产物；
解析时即丢弃 `rtp://`、`rtsp://`、`http(s)://…m3u8` 等播放地址，TSV 中不含任何直播地址、IP 或鉴权参数。

| 仓库 | HEAD | 许可 | 用途 |
|---|---|---|---|
| [LionixQ/Zhejiang_Telecom_IPTV](https://github.com/LionixQ/Zhejiang_Telecom_IPTV) | `47f9bc0f3b` | 未声明 | 运营商频道叫法、浙江地方台 |
| [xisohi/CHINA-IPTV](https://github.com/xisohi/CHINA-IPTV) | `dcc38edf0a` | 未声明 | 名称语料体量最大（31 省 × 4 运营商） |
| [CCSH/IPTV](https://github.com/CCSH/IPTV) | `56a2803684` | MIT（仅代码） | 地方台/港澳台清单、台标（本库已在用 `ccsh` 系 763 张） |
| [kakaxi-1/IPTV](https://github.com/kakaxi-1/IPTV) | `a2fd208a22` | 未声明 | 港澳台频道名偏多 |

**边界**：只存派生的名称/URL 元数据，不复制上述仓库的任何文件内容；频道数据仍以广电总局/省局/台官网为准，社区仓库只用来**发现缺口**。

## 二、文件与列

| 文件 | 行数 | 列 | 说明 |
|---|---:|---|---|
| `alias-candidates.tsv` | 834 | `number` `channel` `id` `variant` `repos` `score` `method` `status` | 别名候选；`repos` 为出现该叫法的仓库，两个以上仓库同时出现即多源一致（159 条） |
| `logo-gap.tsv` | 107 | `number` `channel` `mediaType` `level` `repo` `repo_path` `url` `ambiguity` `has_logo` `width` `height` `kind` `size_check` `note` | 653 个缺口频道中有候选台标的 74 个频道、105 条直链（已逐张下载验证为真 PNG、宽 ≥100px） |
| `logo-source-backfill.tsv` | 49 | 同上（无 `note`） | 有台标但缺来源 URL 的 28 个频道的候选来源 |
| `hmt-candidates.tsv` | 271 | `name` `key` `region` `repos` `groups` | 港澳台频道名候选（CCSH `主频道/港澳台.txt` 为主） |
| `local-candidates.tsv` | 4,267 | `name` `key` `province` `repos` `groups` `tag` | 地方台/县级台候选，2,527 条带省归属；**不是持证名录** |
| `guangbomi-tv.tsv` | 1,022 | `prov` `name` `logo` `href` | 广播迷电视列表全量快照（33 个地区入口 + 分页，**每条都带台标 URL**）。站点自报 2,182 台，实际只抓到 1,022 条（其分页与计数不可靠，已记录在 [guangbomi.md](guangbomi.md)） |
| `guangbomi-tv-vs-nrta.tsv` | 1,006 | `prov` `name` `logo` `href` `verdict` `matchNumber` `matchName` `nrtaInstitution` `inLibNoLogo` | 电视条目逐条回溯：`1` 已在本库 752 / `2` 名录列了该频道、本库缺 **1**（新疆影视频道，实为本库「新疆汉语影视频道」，同频道不同叫法）/ `3` 机构在册但名录未列该频道 138 / `4` 总局查无此机构 115。**结论：电视也零新增** |
| `logo-gap-guangbomi.tsv` | 95 | `number` `name` `gbmName` `logoUrl` | 本库无台标的电视频道中、广播迷有图可作占位的清单。**注意**：广播迷图是白底 JPG（实测 400×400 / 288×180，无 alpha），不满足 `images/channels/raw/` 的「真 PNG」要求，须去背转 PNG 才能入库；且无授权、图床无 HTTPS 且要 Referer |
| `guangbomi-vs-nrta.tsv` | 1,684 | `prov` `name` `freq` `href` `verdict` `matchNumber` `matchName` `nrtaInstitution` `program` | 广播迷条目逐条回溯广电总局名录的判定：`1` 已在本库 808 / `2` 名录列了该频道、本库缺 43（经同频比对 33 条是**别名**，非缺台）/ `3` 机构在册但名录未列该频道 429 / `4` 县级机构在册但名录不列频道名 165 / `5` 总局查无此机构 239。**只有 1、2 之内能确认的才补，3/4/5 按「总局没有就不补」处理**，原始数据仍留在 `guangbomi-radio.tsv` |
| `guangbomi-radio.tsv` | 1,890 | `prov` `name` `freq` `title` `href` | 广播迷 guangbomi.com 广播列表全量快照（37 个地区入口 + 分页）：站点自报 2,122 台，去重后 1,890 条，其中 1,774 条带频率串。**层级 3**，判档与使用边界见 [guangbomi.md](guangbomi.md) |
| `guangbomi-changes.tsv` | 86 | `eventDate` `publishDate` `type` `channel` `newName` `number` `name` `mediaType` `province` `gbmName` `gbmHref` `broadcaster` `evidence` `url` | 广播迷 /news/radio（频道资讯）+ /news/jiemu（节目资讯）里抽出的**频道级变动事件**：停播 2 / 更名 5 / 复播 3 / 改版 28 / 开播 45 / 频率调整 3，年份 2011 15 / 2012 39 / 2013 27 / 2023 5；29 条能对上本库台号。**层级 3，只作沿革线索**（P2-4 底稿），见 [guangbomi.md](guangbomi.md) §十 |
| `frequency-need-verify.tsv` | 430 | `number` `name` `level` `province` `freqCount` `sourceTier` `issue` `action` `sources` | 已有频率但**来源一般**的频道：413 条只靠层级 3（百科 / 聚合站 / 台标图面），17 条为层级 2 缺来源日期。由 `scripts/gen_frequency_verify.py` 从 `channels.json` 现算；数据**照常发布不下架**，`action=补日期` 补日期，`action=等更优来源替换` 只在出现层级 1/2 且带公告日期的来源时才替换 |
| `frequency-tsv-drift.tsv` | 0 | `number` `name` `oldCount` `newCount` `kind` `note` | 已知漂移已逐条核对并清零；当前仅保留表头作为登记入口。62 个旧漂移的修正是：38 条 tsv-only 补入 `channels.json`、31 条 json-more 补入 `frequencies.tsv`、1 条来源差异按多源合并 |

## 三、使用纪律

1. **候选 ≠ 数据**：任何一条都要有官方来源 URL 才能进 `channels.json` / `aliases.curated.tsv`；
2. **台标默认回源重取**：`logo-gap.tsv` 的 URL 是社区二手图，按 [logo-spec.md](logo-spec.md) 先当线索、回官方/百科取原图再写 `channels[].refs.logoSource`。**例外**：2026-12 补充批次直接下载了源清单里的台标，条件是「原样下载 + 校验为真图片 + 内容宽 ≥100px」，来源记 `refs.logoSource`（`logoSourceTier = 3`，聚合站二手图），未达门槛的源图记在 `tmp/supp/logo-too-small.tsv`；
3. **广播台标高风险**：IPTV 仓库的台标基本是电视台标，同名电台常被「借用」，`logo-gap.tsv` 的 `note` 已标 40 个广播频道，入库前须确认是电台自己的图；
4. **地方台/港澳台默认不入库，例外走 [decisions.md](decisions.md) §10**：运营商上线目录 ≠ 广电持证名录。2026-12 的补充批次按「机构在册 + 源清单多源一致」两条腿收录并逐条标 `refs.evidenceTier`；此后新增的地方台仍先走官方来源核验；
5. 候选文件不参与构建：`scripts/build.py`、`scripts/validate.py` 都不读这个目录；
6. **频率返工清单单独成表**：`frequency-need-verify.tsv` 不是候选频道，而是「数据已在库、来源一般」的改进清单——
   补日期以公告/页面自身的时间为准，不拿抓取时间凑数；**层级不足只是标注，不是下架理由**。

## 四、别名候选的对拍结论

`alias-candidates.tsv` 的 834 条**不能批量入库**。用两条独立线索对拍（上游仓库的归属 + 名称匹配脚本，当时为 `scripts/match.py`，其归一化逻辑现迁在 `scripts/name_norm.py`）后发现：

| 判定 | 条数 | 说明 |
|---|---:|---|
| 采纳（人工核验） | 3 | 与人工核验的旧称/简称一致，已并入 `aliases.curated.tsv` |
| 质量/测试标签 | 30 | `CCTV6原画`、`CCTV16UD`、`CCTV13高清测试` 这类清晰度或测试源标签，不是频道别名 |
| 疑似错配（兄弟频道歧义） | 76 | 与同系列另一频道的共同前缀更长，例如「CCTV-4中文国际 **美**」被归到欧洲分版、「南京少儿」被归到南京新闻综合频道 |
| 人工核验 | 725 | 需逐条对官方来源确认 |

逐条判定见 `alias-review.tsv`（列 `verdict`）。另人工补录了 12 条**不在候选池里**也成立的旧称/简称：
东南卫视、海峡卫视、旅游卫视、BTV 文艺/体育/影视/财经、卡酷动画/BTV卡酷少儿/北京KAKU少儿、CCTV-12法制、CCTV-4中文国际 欧。

结论：社区别名候选只能当年**线索**，采纳前必须人工确认真的是同一频道；批量自动合并会把「清晰度标签」和「同系列误配」带进正式数据。

## 五、台标候选的使用结果

`logo-gap.tsv` 覆盖 74 个频道（107 条直链）：电视 34、广播 40。电视台标处理结果：

- **20 张已入库**：落到 `images/channels/raw/<台号>.png`，`channels[].refs.logoSource` 记原始 URL；
- **13 张跳过**：候选图与同城兄弟频道现有台标**字节完全相同**，说明上游是「一台一站一张图」的站点级通用图。
  直接入库会让两个频道共用同一张 logo（`validate.py` 会报内容重复），需人工确认是共用还是另找单频道图；
- **34 个里的 `0000000919` 不处理**：该图此前已确认是 CCTV-5+ 标志，故意移除；
- **40 个广播候选未动**：IPTV 仓库几乎只有电视台标，同名电台多为借用，须先确认是电台自己的图。

结果：raw 1,248 → 1,277，无台标频道 653 → 624（电视 282 / 广播 342）。

### 13 组「同城共用站标」的处理（人工确认）

- 13 张候选经人工比对后**全部采用**：同城两个频道共用一张站标，已落到 `images/channels/raw/<台号>.png`，
  `channels[].refs.logoSource` 记原始 URL；复核用的临时材料（`logo-dup/`、`logo-dup-review.tsv`）用完即删；
- `1100000009` 用的是「4K超清 北京 IPTV+」频道卡而非台标，由维护者确认保留；
- 同时删除 2 个**广播**频道误用的电视台标（`1100001001` 北京新闻广播、`2107001001` 锦州新闻广播），
  以及 2 张误收的非台标（`1307001003` 话筒照片、`4211001001` 电视台大楼照片）；
- 代价：内容重复的台标组 6 → **17 组（18 个文件）**、`validate.py` 警告 26 → 37，这是接受站标的必然结果；
  要消掉只能逐频道补单独台标，见 TODO 的 P1-3。

## 六、设备库缺口清单（data/devices/candidates/）

`model-gaps.tsv` 从 `data/devices/models.json` 现算得出，101 条（一个机型可能同时缺多项）：

| 缺口 | 条数 | 补齐要求 |
|---|---:|---|
| `product-image` | 19 | 补 `images[]`：`path` + `sourceUrl` + `pageUrl` + `caption`，图片落到 `images/devices/<model-id>.jpg` |
| `cpu` | 51 | 补 `hardware.cpu`；证据来自厂商官网/运营商集采公告/拆机帖，等级记 B 或 C 并写 `refs` |
| `evidence-C` | 71 | 单一论坛或电商线索，需第二个独立来源互证后升 B |

列：`kind` `model_id` `brand` `model` `type` `carriers` `missing` `existing_refs` `suggested_action`。
`existing_refs` 是该机型已登记的来源 URL，可作为核查起点。

> 用检索批量补 CPU 的效果：51 个机型只命中 1 条「型号 + 芯片」同现的标题，且是**同系列另一型号**，
> 因此没有写入任何推测值 —— 这类信息必须逐机型开页面核验。

## 七、供应商 LOGO 盘点（data/devices/candidates/vendor-logo-audit.tsv）

`brands.json` 的 24 个品牌逐个记录：`brand` / `fullName` / `px` / `alpha` / `source` / `verdict` / `note`。

- 判定：可用（宽 ≥512）17 家 / 偏低（300–511）4 家 / 需重做（<300）3 家；
- `alpha` 列区分「透明」与「白底」：24 家现已全部为透明通道；
- 图搜来源记在 `brands[].logoSource`，注意有些是媒体/素材站转载（如 StickPNG、凤凰网），不是厂商官网。

## 八、第三方线索站：广播迷（guangbomi.com）

实测评估判档**层级 3（参考）**，完整结论与抓取参数见 [guangbomi.md](guangbomi.md)。要点：

- 规模不小（广播 2,122 / 电视 2,182 / 播出机构 219 家，**颗粒度到县级**，列表页直接带频率），
  但无数据出处、用词停在 2018 年前、站方自述「内容均转载互联网」→ **只能进候选池，不能当事实**；
- 可能的用途有四个：发现缺口、与总局/省局对拍、别名候选（逐条回源后才升级）、**频道沿革线索**——
  其 /news/radio 与 /news/jiemu 共 526 篇资讯里抽了 86 条「停播/改版/开播/更名/复播/频率调整」，见 `guangbomi-changes.tsv` 与 [guangbomi.md](guangbomi.md) §十（覆盖 2011–2013 + 2023，无出处）；
- 台标虽无水印，但图床**无 HTTPS + Referer 白名单 + 无授权**，只可作占位，正式素材须自有或获授权；
- 别信它的总数与级别筛选计数（已实测有 bug），总数只能逐省列表累加。

## 九、再生方式

采集脚本（`collect.py` / `build_candidates.py` / `build_logo_gap.py` / `merge_candidates.py`）与原始快照留在本地 `tmp/research/20261201-iptv-repos/`，按本文件第一节的 HEAD 可复现；`tmp/` 不入库。
如需长期保留脚本，另开一次提交把它整理成 `scripts/research/`（当前未做）。
