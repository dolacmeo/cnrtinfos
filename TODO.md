# TODO

> 排序原则：L1 补齐项目遗漏 → L2 补数据 → L3 清洗 → L4 核验 → L5 人工。同层先批处理、先做能解锁下游的。
> 口径类结论见 [docs/decisions.md](docs/decisions.md)；本文只列未完成项。

## 现状

| 指标 | 现值 | 缺口 |
|---|---|---|
| 频道记录 | 2,124（电视 1,114 + 广播 1,010） | 国内 2,044 + 港澳台 80（香港 29 / 澳门 8 / 台湾 43） |
| 台标 raw | 1,601 张 | 523 个频道无台标（电视 218 / 广播 305；市 451 / 省 58 / 央 7 / 县 7） |
| 台标来源 | 已回填 163 / 203 | 40 张缺 `refs.logoSource` |
| 台标质量 | — | 5 张真小；HOY 3 张内容宽 72；36 组内容重复；11 张画布 ≥100 但内容 <100 |
| 台标候选 | `alternates/` 293 张 + `meta.tsv` | 待审核采纳 |
| 广播频率 | 943 个频道 / 2,508 条 | 27 个频道无频率（大陆口径；港澳台另 39） |
| 设备库 | 25 品牌 / 290 机型 / 279 图 / 250 有 CPU | 11 无图；40 无 CPU；证据 C 64 条 |
| 供应商 LOGO | 24 张 | 3 张偏小（guangdianhuijia / tianyi / zhaoneng） |
| 政策法规 | 主库 17 + 参考档 27 | — |
| 核验基础设施 | `tools/review.html`、`data/review/state.json`、`data/verified/manifest.tsv` | 核验单尚为空表，待投入使用 |

> 数字以 `python scripts/validate.py` 与 `dist/cnrtinfos.json` 的 `stats` 为准。

## 1. L1 补齐项目遗漏

无未完成项。

## 2. L2 补齐缺失数据

### 2.1 台标 / 品牌

- [ ] **L2-01 · 台标补齐** —— 国内缺 523 张。缺口允许长期空缺（[docs/decisions.md](docs/decisions.md) §3），只在遇到官方微博 / 公众号头像、台站官网素材时顺带补。新图先进候选池 `images/channels/alternates/`，审核页按 `pick` 采纳；广播候选先确认不是借用电视台标。公众号 / 微博取图方法见 [docs/wechat-avatars.md](docs/wechat-avatars.md)。
- [ ] **L2-02 · 台标来源补注 40 张** —— 36 个频道在蜻蜓FM 无台站页（安徽 6 / 山东 4 / 山西 4 / 河北 4 / 吉林 2 / 广东 2 / 广西 2 / 江苏 2 / 湖北 2 / 黑龙江 2 / 贵州 2，其余各 1），4 个有站页但封面与 raw 不符（3700000800、5200000005、5200000800、2302000002）。官网 / 百科 / 云听均未过像素判定，按口径留空不猜。回源判定见 [docs/decisions.md](docs/decisions.md) §3；底稿 `data/channels/candidates/logo-source-resolved.tsv`。
- [ ] **L2-03 · 台标小图换源** —— `2106000002`、`3202000003`、`4104000004`、`4418001001` 无更清源；`4413001001` 惠州 273 宽且 HZTV-1 口径存疑；HOY 76 / 77 / 78 官方仅 112×50。候选表 `data/channels/candidates/logo-replacements.tsv`。
- [ ] **L2-04 · 台标重复组 36 组** —— 国内 26 + 港澳台 10（TVB / HOY / ViuTV、華視、台視、中視、公視、警廣、教育電臺、商業電台等同城或同台共用站标）。能找到独立台标就换，找不到在 L4-04 标「共用」。
- [ ] **L2-05 · 供应商 LOGO 换源 3 张** —— guangdianhuijia 319 / tianyi 340×45 / zhaoneng 255，暂无 ≥512 的官方源。

### 2.2 频率

- [ ] **L2-06 · 广播频率补 27 个频道** —— 总局表停更在 2016-09-30，增量靠省局 / 通管局公示与台站官网，按 [docs/frequency-sources.md](docs/frequency-sources.md) 的排名做。补数口径见 [docs/decisions.md](docs/decisions.md) §2；逐条记 `source` / `updatedAt` / `sourceTier`，同步 `refs.frequencyUpdatedAt`。

### 2.3 频道 / 地区

- [ ] **L2-08 · 县级频道** —— 总局《县级广播电视播出机构名录》2,097 家已入快照（只有机构、无频道清单）；频道名从 `data/channels/candidates/local-candidates.tsv` 4,267 条（2,527 带省归属）逐条核验，先用现有 8 条县级频道做模板试点；判定归 L4-05。

### 2.4 设备 / 沿革

- [ ] **L2-09 · 设备库补图 11 / CPU 40** —— 剩余多为运营商定制机，公开渠道只发固件不发规格书；再补需付费固件站账号或实物拆机。已查过的来源记在 `data/devices/models.json` 的 `notes`。
- [ ] **L2-10 · 沿革事件数据** —— `data/channels/history.json` 现有 7 条（verified 1 / candidate 6）。86 条广播迷线索（层级 3，2011–2013 / 2023）先以 `candidate` 入库，29 条已对上本库台号，逐条回源后再升 `verified`；后续按季度补总局 / 省局公告。核查到的变更一律先写 `history.json`；采集时发现的线索追加到 `data/channels/candidates/history-candidates.tsv`，复核后升入。

## 3. L3 清洗与优化

- [ ] **L3-01 · 台标 refine 定稿** —— `images/channels/refine/` 目前 0 张；人工跑 `python scripts/build_logos.py refine` 并抽查，难例写 `refine-overrides.tsv`。SVG raw 不走 refine。
- [ ] **L3-02 · `final/` 512×512 成品** —— 依赖 L3-01；`python scripts/build_logos.py final`。
- [ ] **L3-03 · `x256/` 256 方块图** —— 依赖 L3-01；`python scripts/build_logos.py x256`。
- [ ] **L3-04 · 台标雪碧图** —— 按台号首位分组、每行 16 个，输出 `images/channels/sprite/index.json`；依赖 L3-01 与审核选图。现有 `build_logos.py sheet` 不是雪碧图，需新写。
- [ ] **L3-05 · 文档数字回填** —— README / docs 里散落的统计数字统一以 `validate.py` + `dist/cnrtinfos.json` 重算。
- [ ] **L3-06 · 候选池收敛** —— 依赖 L2-01 / L4-05；`alternates/` 采纳后清未选图与 `meta.tsv` 行；港澳台 / 地方台候选判定后移出或标 `rejected`。

## 4. L4 人工核验与标记

- [ ] **L4-01 · 别名候选核验 725 条** —— `data/channels/candidates/alias-review.tsv`；优先多源一致的 131 条与同名卫星频道（东南卫视 / 海峡卫视 / 旅游卫视），逐条补来源 URL。
- [ ] **L4-02 · 频率弱来源 126 个频道** —— `data/channels/candidates/frequency-need-verify.tsv`；数据保留、只标注层级，有层级 1/2 且带公告日期才替换。
- [ ] **L4-03 · 设备证据 C→B 64 条** —— 给 `models.json` 的规格补第二来源；验收 `validate.py` 通过且 `stats` 同步。
- [ ] **L4-04 · 台标内容复核** —— 36 组重复判「共用 / 待替换」；抽查非台标。现有校验只查 PNG / SVG 格式与 viewBox，查不了语义内容。
- [ ] **L4-05 · 县级候选判定** —— 4,267 条候选待判，理由入 `data/channels/candidates/`，结果落 `data/review/state.json`。
- [ ] **L4-06 · 核验标记运营** —— 推广 `data/verified/manifest.tsv` 与 [docs/review.md](docs/review.md) 工作流；每条人工核验数据有 `verified_by` / `verified_at`。

## 5. L5 人工处理

- [ ] **L5-01 · 台标抠图执行** —— 人工跑 `build_logos.py refine` 并抽查，难例写 `refine-overrides.tsv`。是 L3-01 / L3-02 / L3-03 的前置。
- [ ] **L5-02 · 供应商 LOGO 重做 2 张** —— mobaihe 169 / youhua 225 需重新裁边或重绘到 ≥300px；盘点见 `data/devices/candidates/vendor-logo-audit.tsv`。
- [ ] **L5-03 · 文档英文版** —— README 已有英文摘要；`docs/` 各篇补英文。

## 6. 工程与发布

- [ ] **G-01 · `dist/` 路径变更通知** —— schema `$id` 已变；外部消费方引用旧路径的，在 README 标失效或留过渡期副本。
- [ ] **G-03 · Release 打包** —— Release 时打 `logos.zip` / `cnrtinfos.zip`。

## 7. 待决策 / 待核实

- [ ] **D-02 · 频率口径统一** —— 明确「无频率」分母是否含港澳台 / 付费；当前 27 个是大陆广播口径（港澳台另 39）。
- [ ] **D-03 · 是否新立缺项模块** —— ① IPTV 同播统一序号映射（广电办发〔2026〕125 号指南已收）② 省级有线网络公司名录。
- [ ] `0000000919`「体育赛事」（付费）在总局付费名录中归属机构为空，与 CCTV-5+ 体育赛事频道是否同一服务未证实；付费名录另有 40 条同样缺归属机构，暂按序号归属。
- [ ] CCTV-4 系列、CCTV-5 / CCTV-5+ 的既有别名归一化后同名（8 组），同媒体内无法精确区分，待人工拆分。
