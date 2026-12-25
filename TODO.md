# TODO

> 排序原则：L1 补齐项目遗漏 → L2 补数据 → L3 清洗 → L4 核验 → L5 人工。同层先批处理、先做能解锁下游的。
> 口径类结论见 [docs/decisions.md](docs/decisions.md)；本文只列未完成项。
> 数字以 `python scripts/doc_stats.py` 与 `dist/cnrtinfos.json` 的 `stats` 为准（最新 Release 20261225；`main` / HEAD 未发布，正文统计按 HEAD）。

## 现状

| 指标 | 现值 | 缺口 |
|---|---|---|
| 频道记录 | 4,540（电视 2,736 + 广播 1,804） | 国内 4,416 + 港澳台 124（香港 40 / 澳门 12 / 台湾 72） |
| 台标 raw | 2,083 张（电视 1,274 / 广播 809） | 2,457 个频道无台标（电视 1,462 / 广播 995；市 701 / 省 421 / 县 1,305 / 央 30） |
| 台标覆盖率 | 45.88%（电视 46.56% / 广播 44.84%） | 同上 |
| 台标 x256 / 雪碧图 | 2,083 / 2,083（18 张雪碧图） | — |
| 台标来源 | 有图 2,083 张中 1,985 张已写 `refs.logoSource` | 98 张有图缺来源；另 21 条记录有来源但无图 |
| 台标质量 | — | 77 张内容宽 <100px（画布 <100 的 66 张）；55 组内容重复（53 组已登记共用 + 2 组未登记）；HOY 3 张内容宽 72 |
| 台标存疑池 | `images/channels/doubt/` 0 张（仅 `meta.tsv`） | 待清理旧说明或补候选 |
| 广播频率 | 1,348 个频道 / 3,122 条 | 456 个频道无频率（县级 173 / 省级 192 / 市级 84 / 中央 30；以 doc_stats 为准） |
| 设备库 | 25 品牌 / 290 机型 / 279 图 / 250 有 CPU | 11 无图；40 无 CPU；证据 C 64 条 |
| 网站目录 | 88 个站点 | — |
| 供应商 LOGO | 24 张 | 7 张待跟进（4 偏低：guangdianhuijia / inspur / tianyi / zhaoneng；3 需重做：gci / mobaihe / youhua） |
| 政策法规 | 主库 17 + 参考档 27 | — |
| 发布产物 | `tv.json` / `radio.json` / `logos-*.json` / CSS / JS / `devices.json` / `websites.json` | — |
| 核验基础设施 | `tools/review.html`、`data/review/state.json`（1,608 条）、`data/verified/manifest.tsv`（0 条）；审核台 13,946 条（人工已审核 1,603 / 机检通过 3,655） | 核验单待投入使用 |

## 1. L1 补齐项目遗漏

- [x] **L1-01 · 审核台机检 / 人工拆分** —— manifest 新增 `auto`；`approved` 只含人工审核，机检不计入人工完成率。
- [x] **L1-02 · 频率孤儿行与 CI 门禁** —— 删除 23 行孤儿 / 重复频率；CI 加 `gen_frequencies.py --check` 与 `gen_frequency_verify.py --check`。
- [x] **L1-03 · NRTA 统计差异登记** —— 宿州广播电视台写入 `data/cnnrta/count-exceptions.tsv`；未登记差异会使 `gen_cnnrta.py --check` 失败。
- [x] **L1-04 · 频率源表漂移逐条核对** —— 62 个漂移频道已逐条核对并合并：38 条 tsv-only 频率补入 `channels.json`、31 条 json-more 补入 `frequencies.tsv`、1 条来源差异按多源合并解决；漂移清单当前 0 条。
- [x] **L1-05 · 补齐活文档一致性门禁** —— `doc_stats.py` 增加审核 / 弱来源 / 漂移 / 台标来源口径；`tests/test_doc_numbers.py` 加正向数字与旧值 `assertNotIn`；CI 单元测试覆盖。

## 2. L2 补齐缺失数据

### 2.1 台标 / 品牌

- [ ] **L2-01 · 台标补齐 2,457 张** —— 电视缺 1,462、广播缺 995。缺口允许长期空缺（[docs/decisions.md](docs/decisions.md) §3），只在遇到官方微博 / 公众号头像、台站官网素材时顺带补。2026-12-25 子代理补 39 张：电视 9 张（合肥 5 / 石家庄 4，官方站点头图，同台共用）+ 广播 30 张（fanmingming/live radio 镜像，4 组同台共用已登记）。新图先进 `images/channels/doubt/` 存疑池，审核页按 `pick` 采纳；广播候选先确认不是借用电视台标。取图方法见 [docs/wechat-avatars.md](docs/wechat-avatars.md)。
- [ ] **L2-02 · 台标来源补注 98 张** —— 逐条回源（蜻蜓FM 台站页 / 官网 / 百科 / 云听）并写 `refs.logoSource`；无法过像素判定的按口径留空，不猜。回源判定见 [docs/decisions.md](docs/decisions.md) §3。
- [ ] **L2-03 · 台标小图换源** —— `2106000002`、`3202000003`、`4104000004`、`4418001001` 无更清源；`4413001001` 惠州 273 宽且 HZTV-1 口径存疑；HOY 76 / 77 / 78 官方仅 112×50。候选表 `data/channels/candidates/logo-replacements.tsv`。
- [ ] **L2-04 · 台标重复组 55 组** —— 53 组已登记共用（137 个文件）+ 2 组未登记（`0000000077`/`3100000913`、`0000000081`/`3300000901`）。未登记组先判「共用」并写入 `logo-shared.tsv`，或换独立标。
- [ ] **L2-05 · 供应商 LOGO 换源 4 张** —— guangdianhuijia 328×152 / inspur 414×74 / tianyi 340×53 / zhaoneng 300×290，暂无 ≥512 的官方源；另 3 张需重做见 L5-02。

### 2.2 频率

- [ ] **L2-06 · 广播频率补 456 个频道** —— 2026-12 已补 365 个（总局 2016 表 84 个 + 总局县级通用条目 165 个 + 广播迷 116 个），本轮漂移核对补 17 个频道、子代理补 23 个频道，仍缺 456。总局表停更在 2016-09-30，增量靠省局 / 通管局公示与台站官网，按 [docs/frequency-sources.md](docs/frequency-sources.md) 的排名做。补数口径见 [docs/decisions.md](docs/decisions.md) §2；逐条记 `source` / `updatedAt` / `sourceTier`，同步 `refs.frequencyUpdatedAt`。

### 2.3 频道 / 地区

- [x] **L2-08 · 县级频道** —— 2026-12 已并入 1,083 条县级频道（含 854 条机构在册的 `county-channels`、135 条回查到机构的 `county-not-in-nrta`），口径见 `docs/decisions.md` §10；机构在册只证明机构，频道名仍未逐条官方核验，`refs.evidenceTier` / `refs.evidenceBasis` 已分级。

### 2.4 设备 / 沿革

- [ ] **L2-09 · 设备库补图 11 / CPU 40** —— 剩余多为运营商定制机，公开渠道只发固件不发规格书；再补需付费固件站账号或实物拆机。已查过的来源记在 `data/devices/models.json` 的 `notes`。
- [ ] **L2-10 · 沿革事件数据** —— `data/channels/history.json` 现有 21 条（verified 7 / candidate 14）。86 条广播迷线索（层级 3，2011–2013 / 2023）先以 `candidate` 入库，29 条已对上本库台号，逐条回源后再升 `verified`；后续按季度补总局 / 省局公告。核查到的变更一律先写 `history.json`；采集时发现的线索追加到 `data/channels/candidates/history-candidates.tsv`，复核后升入。

## 3. L3 清洗与优化

- [ ] **L3-01 · 台标 refine 定稿** —— `images/channels/refine/` 目前 250 张；人工跑 `python scripts/build_logos.py refine` 并抽查，难例写 `refine-overrides.tsv`。SVG raw 不走 refine。
- [ ] **L3-02 · `final/` 512×512 成品** —— 依赖 L3-01；`python scripts/build_logos.py final`。
- [x] **L3-03 · `x256/` 256 方块图** —— 已生成 2,083 张（PNG + WebP，四周留白 10px），`build_logos.py x256` 可重建。
- [x] **L3-04 · 台标雪碧图** —— 按 `电视/广播` + 台号首位分组、每行 16 格，输出 `images/channels/matrix/sprite-*.png/.webp` 与 `index.json`（`build_logos.py sprite`）。
- [x] **L3-05 · 文档数字回填** —— README / docs 里的统计数字统一以 `python scripts/doc_stats.py` + `dist/cnrtinfos.json` 重算；2026-12 已回填 README / TODO / data-model / web-assets / logo-spec / devices-sources / websites / review。
- [ ] **L3-06 · 候选池收敛** —— 依赖 L2-01 / L4-05；`doubt/` 采纳后清未选图与 `meta.tsv` 行；港澳台 / 地方台候选判定后移出或标 `rejected`。

## 4. L4 人工核验与标记

- [ ] **L4-01 · 别名候选核验 725 条** —— `data/channels/candidates/alias-review.tsv`；优先多源一致的 131 条与同名卫星频道（东南卫视 / 海峡卫视 / 旅游卫视），逐条补来源 URL。
- [ ] **L4-02 · 频率弱来源 430 行** —— `data/channels/candidates/frequency-need-verify.tsv`（413 条只靠层级 3、17 条缺来源日期）；由 `python scripts/gen_frequency_verify.py --check` 现算，数据保留、只标注层级，有层级 1/2 且带公告日期才替换。
- [ ] **L4-03 · 设备证据 C→B 64 条** —— 给 `models.json` 的规格补第二来源；验收 `validate.py` 通过且 `stats` 同步。
- [ ] **L4-04 · 台标内容复核** —— 55 组重复判「共用 / 待替换」；抽查非台标；`doubt/` 当前 0 张，新增候选逐张判定。现有校验只查 PNG / SVG 格式与 viewBox，查不了语义内容。
- [ ] **L4-05 · 县级候选判定** —— 补充批次 1,841 条已按两条腿并入（`refs.evidence` 分级），候选池 4,267 条仍待判；本轮未并入的 2 条同名重复与 4 条「机构待核实」需单独复核。
- [ ] **L4-06 · 核验标记运营** —— 推广 `data/verified/manifest.tsv` 与 [docs/review.md](docs/review.md) 工作流；每条人工核验数据有 `verified_by` / `verified_at`。

## 5. L5 人工处理

- [ ] **L5-01 · 台标抠图执行** —— 人工跑 `build_logos.py refine` 并抽查，难例写 `refine-overrides.tsv`。是 L3-01 / L3-02 的前置。
- [ ] **L5-02 · 供应商 LOGO 重做 3 张** —— gci 226×36 / mobaihe 169×185 / youhua 225×54 需重新裁边或重绘到 ≥300px；盘点见 `data/devices/candidates/vendor-logo-audit.tsv`。
- [ ] **L5-03 · 文档英文版** —— README 已有英文摘要；`docs/` 各篇补英文。

## 6. 工程与发布

- [x] **G-01 · Web 产物与静态托管** —— `dist/tv.json` / `radio.json` / `logos-*.json` / `cnrtinfos.css` / `cnrtinfos.js` 已随 20261206 与 20261207 版发布；产物只以日期标签与 `latest` 提供（不留远端分支）。
- [x] **G-02 · Release 打包** —— `package_release.py` 产出 `cnrtinfos-<版本>.zip` / `cnrtinfos-logos-<版本>.zip` / `SHA256SUMS.txt` / `EMBED-MANIFEST.txt`，附于 GitHub Release。
- [ ] **G-03 · 版本号迁移说明** —— 20261206 起版本号改为日期格式（`YYYYMMDD`），早期 `1.0.0` 标签仅保留在历史；外部引用旧版本的需改指 `latest` 或新标签。
- [ ] **G-04 · CDN 缓存刷新自动化** —— 目前发布后手动 `curl https://purge.jsdelivr.net/gh/dolacmeo/cnrtinfos@dist`；可考虑在 CI 加一步。
- [ ] **G-05 · CI 覆盖 Web 产物** —— `build_web.py --check` 与 `tests/test_web_artifacts.py` 已入 CI；后续补 HTML 演示页的冒烟测试。
- [x] **G-06 · 新产物随下版发布** —— 20261207 已发布（<https://github.com/dolacmeo/cnrtinfos/releases/tag/20261207>）：`dist/devices.json`、`dist/websites.json`、`EMBED-MANIFEST.txt` 与兼容承诺（[docs/decisions.md](docs/decisions.md) §9）生效；jsDelivr 日期标签与 `latest` 均返回 200，`validate.py` 与 `package_release.py` 自洽性检查覆盖。
- [ ] **G-07 · 20261225 之后批次发布** —— HEAD 为 4,540 条 / 2,083 图，尚未打标签；下一日期版本待维护者确认，不能复用或改写 20261225。

## 7. 待决策 / 待核实

- [ ] **D-02 · 频率口径统一** —— 明确「无频率」分母是否含港澳台 / 付费；当前 456 个（2026-12 补 365 + 漂移核对 17 + 子代理 23 后）。
- [ ] **D-03 · 是否新立缺项模块** —— ① IPTV 同播统一序号映射（广电办发〔2026〕125 号指南已收；已决议不在本项目做，由 IPTV 侧对齐，见 [docs/doplayer-fixlist.md](docs/doplayer-fixlist.md) R-3）② 省级有线网络公司名录。
- [ ] `0000000919`「体育赛事」（付费）在总局付费名录中归属机构为空，与 CCTV-5+ 体育赛事频道是否同一服务未证实；付费名录另有 40 条同样缺归属机构，暂按序号归属。
- [ ] CCTV-4 系列、CCTV-5 / CCTV-5+ 的既有别名归一化后同名（8 组），同媒体内无法精确区分，待人工拆分。
