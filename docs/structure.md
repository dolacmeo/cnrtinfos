# 目录与文件存放规范

> 新增数据、图片、脚本、文档前先读这一篇：哪类文件放哪里、怎么命名、是不是产物。

## 一、顶层目录

| 目录 | 放什么 | 入库 | 由谁产生 |
|---|---|---|---|
| `data/` | 数据真源：频道、总局名录快照、设备（品牌/机型）、服务商、网站目录 | ✅ | 人工 + 脚本 |
| `images/` | 全部图片资产：频道台标、运营商与设备商 LOGO、设备实物照 | ✅ | 人工收集 |
| `dist/` | 发布产物：`cnrtinfos.json` / `channels.min.json` / `schema.json`、设备库 `devices.json`、网站目录 `websites.json`；分媒体 `tv.json` / `radio.json`、台标索引 `logos-*.json`、`cnrtinfos.css` / `cnrtinfos.js` | ✅（必须可复现） | `scripts/build.py`、`scripts/build_web.py` |
| `docs/` | 规格、口径、来源、变更记录、本规范 | ✅ | 人工 |
| `scripts/` | 生成器与校验器（含 Web / Release / CDN 打包） | ✅ | 人工 |
| `web/` | Web 资源源文件：`cnrtinfos.base.css`、`cnrtinfos.js` | ✅ | 人工 |
| `tests/` | 单测与离线夹具 | ✅ | 人工 |
| `tools/` | 审核台：`review.html` 单页外壳 + `review-data/`（按类目懒加载的条目数据），均由 `scripts/gen_review.py` 生成；另有直写启动器 `review-server.cmd` | ✅ | 脚本生成 + 人工 |
| `tmp/` | 采集缓存、探测脚本、一次性草稿 | ❌ `.gitignore` 排除 | 人工 |
| `.github/workflows/` | `ci.yml` 校验 | ✅ | 人工 |

根目录只放：`README.md`、`CONTRIBUTING.md`、`DISCLAIMER.md`、`LICENSE`、`TODO.md`、`requirements.txt`、`.gitignore`。

## 二、data/

| 路径 | 内容 | 命名 |
|---|---|---|
| `data/channels/channels.json` | 频道**真源**（改数据只改这里） | 固定文件名 |
| `data/channels/broadcasters.json` | 清洗后的播出机构表 | 固定文件名 |
| `data/channels/aliases.curated.tsv` | 网络/人工别名表（逐条带来源 URL） | 固定文件名 |
| `data/channels/logo-shared.tsv` | 共用台标清单（台号组 + 原因）；`validate.py` 据此不对已登记的组报内容重复 | 固定文件名 |
| `data/channels/frequencies.tsv` | 广播频率表（逐条带来源 / 来源日期 / 来源层级） | 固定文件名 |
| `data/channels/frequency-sources.tsv` | 频率信息的**官方发布位置清单**（总局栏目 / 省广电局 / 省无委办 / 台站官网，含实测状态），见 [frequency-sources.md](frequency-sources.md) | 固定文件名 |
| `data/channels/history.json` | 频道沿革事件库（开播 / 停播 / 复播 / 更名 / 改版 / 频率调整 / 合并；`candidate` / `verified`，逐条 `sourceUrl`） | 固定文件名 |
| `data/channels/id-migration.tsv`、`id-pinned.txt`、`number-migration.tsv` | id 迁移、人工固定 id、台号迁移留痕 | 固定文件名 |
| `data/cnnrta/` | 广电总局名录快照：解析产物 `YYYY-MM.json`（`scripts/gen_cnnrta.py` 生成） | `YYYY-MM.json` |
| `data/cnnrta/count-exceptions.tsv` | 总局名录「统计列 vs 节目列」已知差异登记；未登记差异会让 `gen_cnnrta.py --check` 失败 | 固定文件名 |
| `data/iptv/` | 境内 IPTV / 互动电视 / 有线专有轮播 / 融媒自办 / 移动电视名录：`channels.tsv` + `operators.tsv`（运营方与关联主体，逐条留一手依据）+ `README.md` 口径 + `research/<日期>/`（检索原件）；频道记录仍在 `channels.json`，以 `refs.iptv` 标记 | 固定文件名；`research/<YYYYMMDD>/R<n>-<主题>.md` |
| `data/cnnrta/raw/<月>/` | 总局原始表，一份一个 `.xlsx`（下发的 `.xls` 入库时一次性转换，不留重复副本）；`manifest.tsv` 记归档与原始文件双份 sha256 / 原文件名 / 发布页 / 自述日期 | 见 [sources.md](sources.md) |
| `data/regulations/` | 用户端法规主库：`pdf/<文号>.pdf`（发布方原件或网页正文转 PDF）、`md/<文号>.md`、`index.json`、`manifest.tsv`；边界 6 + 法务 21 存 `_reference/`；**文件名只用文号，不带标题** | 见 [regulations.md](regulations.md) / [regulations-user.md](regulations-user.md) |
| `data/devices/brands.json` | 设备品牌库（品牌、LOGO 来源、logoSpec）；由 `build.py` 发布为 `dist/devices.json` | 固定文件名 |
| `data/devices/models.json` | 机型详情库（型号、代工尾缀、运营商、规格、产品图与证据）；发布在 `dist/devices.json` 的 `detail` 段 | 固定文件名 |
| `data/provider/carriers.json` | 四大运营商元信息（`logo` 指向 `images/carriers/`） | 固定文件名 |
| `data/websites/websites.json` | 在线视频 / 音频 / 直播网站目录（名称、域名、公司、简介、图标路径与来源）；由 `build.py` 发布为 `dist/websites.json` | 固定文件名 |
| `data/channels/candidates/` | 候选池：别名 / 台标缺口 / 来源补注 / 港澳台 / 地方台，**未经核验、不进构建** | 见 [candidates.md](candidates.md) |
| `data/devices/candidates/` | 设备库缺口清单（缺图 / 缺 CPU / 证据 C），**待核验、不进构建** | `model-gaps.tsv` |

约定：

- `dist/` 是**产物**，永远由 `python scripts/build.py` 重建（含 `devices.json` / `websites.json`），不手改；
- 产物兼容规则（同一 schema 版本只增字段、文件名稳定、日期标签不可变、`dist/` 与 `images/` 同级）见 [decisions.md](decisions.md) §9；
- 数据 JSON 统一 2 空格缩进、UTF-8，生成器保持键顺序；
- 来源一律记进对应记录的 `refs`（如 `refs.logoSource`、`refs.aliasRefs`、`refs.frequencySources`），不为单个字段另建清单文件；
- `data/cnnrta/raw/<月>/` 下的原表**只读**：归档只做格式统一（`.xls` → `.xlsx`，为的是 `openpyxl` 能读）与改名，不改单元格内容；解析产物另存为 `data/cnnrta/<月>.json`，不再保留转换副本；
- 总局表 → 快照 → 播出机构表都是生成物：改源表后用 `python scripts/gen_cnnrta.py --month <月>` 与 `python scripts/gen_broadcasters.py` 重建，二者都支持 `--check`（CI 校验快照/机构表与原件一致）。

## 三、images/

所有图片集中在 `images/`，业务目录内不再放图片。

| 子目录 | 内容 | 命名 |
|---|---|---|
| `images/channels/raw/` | 频道台标原图（PNG，宽度 ≥100px） | `<台号>.png` |
| `images/channels/doubt/` | 台标**存疑池**（只放存疑标记的备选图，审核页并排显示并直接选图，`apply_logo_alternates.py` 按 `pick` 采纳） | `<台号>--<站点>.png` + `meta.tsv` |
| `images/channels/refine/` | **只放从 raw 调整过的图**（与 raw 相同的不重复存放） | `<台号>.png` |
| `images/channels/matrix/` | **雪碧图**：按电视/广播 + 台号首位分组，每行 16 格 | `sprite-<tv\|radio>-<首位>.png` / `.webp` + `index.json` |
| `images/channels/x256/` | 256×256 透明方块图（四周 10px 透明边），PNG（无损）+ WebP | `<台号>.png` / `<台号>.webp` |
| `images/channels/refining/` | 人工处理图片的临时工作区 | — |
| `images/channels/refine-overrides.tsv` | 抠图难例的人工覆盖表（可选） | 台号 + 模式 |
| `images/carriers/` | 运营商标识 | `<carrier-code>.png` 或 `.svg`（`cm`/`ct`/`cu`/`cbn`） |
| `images/vendors/` | 设备商品牌 LOGO（透明底优先） | `<brand-code>.png` |
| `images/devices/` | 设备实物照片 | `<model-id>.jpg` |
| `images/icons/tabler-icons/` | Tabler Icons 的 TV / 播放 / 音视频设备相关 SVG（`outline/` + `filled/`） | 原图标名 `.svg` |
| `images/websites/` | 在线视频 / 音频 / 直播网站图标（PNG / SVG） | `<site-id>.png` / `<site-id>.svg` |

- 台标来源 URL 记在 `data/channels/channels.json` 的 `channels[].refs.logoSource`；
- 设备照片来源 URL 记在 `data/devices/models.json` 的 `images[]`；
- **频道台标不进频道记录**：按上面的目录与命名约定直接取文件（文件在不在 = 有没有该态台标），
  路径只由台标索引 `dist/logos-*.json` 给出；
- 例外是两份额外的发布物：`dist/devices.json` 的 `brands[].logo` 与 `detail.models[].images[].path`、
  `dist/websites.json` 的 `sites[].logo` 都写仓库根相对路径，路径与文件一致性由 `validate.py` 校验。


## 四、docs/

- 一个主题一篇，**不在子目录放 README.md**，目录说明统一写在本文件；
- 现有文档：`data-model.md`（字段口径）、`id-spec.md`（id 规则）、`logo-spec.md`（台标规格）、`sources.md`（来源与夹具授权）、`iptv-sources.md`（境内 IPTV 运营方一手依据与频道名录现状）、`frequency-sources.md`（频率官方发布位置清单）、`guangbomi.md`（第三方线索站评估）、`devices-sources.md`（设备证据）、`regulations.md`（用户端法规主库口径）、`regulations-user.md`（用户关切指南）、`channel-history-sources.md`（频道沿革数据源）、`hmt-sources.md`（港澳台官方源）、`decisions.md`（口径与决策，含产物兼容承诺）、`structure.md`（本文件）、`workflow.md`（协作与提交规矩）、`candidates.md`（候选池使用纪律）、`third-party.md`（第三方依赖与语料）、`icons.md`（图标资源）、`websites.md`（网站图标目录）、`websites-license.md`（许可证补充网站映射）、`review.md`（审核台：类目、五标签、进度口径）、`web-assets.md`（分媒体节目数据、频道图索引、样式表 / 脚本、jsDelivr 与覆盖率）、`scripts.md`（脚本 CLI 契约：输入、输出、退出码、是否写盘）。

## 五、不该入库的东西

- `tmp/` 下的采集缓存、探测脚本、一次性分析结果（`.gitignore` 已排除）；
- 任何播放地址、m3u/m3u8、鉴权参数（仓库红线）；
- `__pycache__/`、编辑器配置、系统临时文件（`.gitignore` 已排除）。
