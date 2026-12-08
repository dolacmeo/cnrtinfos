# doplayer 修正清单

> 状态：已采纳并实施（2026-12-07）；逐条实施记录见 [§6](#6-实施记录2026-12-07)。
> 来源：doplayer（可本地部署的在线播放器）对其上游 cnrtinfos 的依赖缺口。doplayer 项目暂缓启动，先在上游解决。
> 边界：本清单只提「只增不改」的建议，不改 `id`、`number`、现有字段语义与文件路径；`dist/` 仍只能由脚本生成。是否采纳由维护者决定。
> 证据格式：`文件:行号` 相对仓库根目录。
> 优先级：P0 = 不解决则 doplayer 对应栏目无法按需求交付；P1 = 可绕过但会返工或有体验缺口；P2 = 文档与一致性。规模为粗估：小（半天到两天）、中（3–5 天）、大（1–2 周）。

## 0. doplayer 的依赖边界

- doplayer 嵌入本项目的产出物：`dist/`、`images/`（两者必须同级，`README.md:138-140`）与 `scripts/`。它原样提供静态文件并加载 JSON，不经任何服务，也不解析 `data/` 真源。
- cnepg 通过 `CNRTINFOS_PATH` 或 CDN 标签锁定取 `dist/cnrtinfos.json` 与 `min/cnrtinfos.json`（cnepg `collector/anchor.py:13-15,48`）；cnstream 离线导入 Release 包作锚点（cnstream `docs/mapping.md:4-5`）。
- 因此本项目的产物已被三个下游直接读取，兼容规则需要写明。

## 1. 与本项目现有规则的关系

| 规则 | 本清单如何遵守 |
|---|---|
| `dist/` 是产物，只能由脚本生成（`CONTRIBUTING.md:34`、`docs/structure.md:45`、`docs/data-model.md:313-323`） | 新增产物由 `scripts/build.py` 生成，`--check` 必须通过，不手改 |
| 仓库红线：不收播放地址、鉴权信息、EPG 节目单、抓取工具（`docs/decisions.md:50-54`、`docs/structure.md:80-84`、`CONTRIBUTING.md:29,36-40`） | 本清单不引入任何上述内容 |
| ID 规则：`id` 永不变，外部引用一律用 `id`；`number` 只用于排序与索引；`refs.nrtaCode` 与台号不得混用（`docs/decisions.md:35-41`） | 新增映射只引用 `id`，不改 `id` 与台号 |
| 频率口径：存量保留、只标 `sourceTier`（`docs/decisions.md:12-17`） | 不改频率数据 |
| 台标缺口允许长期空缺，不生成占位文件（`docs/decisions.md:19-26`） | 不生成占位图 |

## 2. 条目

### R-1 文档数字漂移（P2 · 小）· 已实施

**现象与证据**：`docs/data-model.md:209` 写「875 个频道 / 2,403 条」频率，`README.md:21` 与 `TODO.md:18` 写「1,308 个频道 / 3,050 条」；`TODO.md:59` 已承认待回填。

**建议**：以 `python scripts/validate.py` 与 `dist/cnrtinfos.json` 的 `stats` 重算并回填文档；无法保证同步的绝对数改为「以 dist stats 为准」。CI 可加文档数字比对。

**验收**：文档中每个统计数字与 `stats` 一致。

### R-2 发布产物缺设备与网站数据（P1 · 小）· 已实施

**现象与证据**

- 设备库独立于 dist，不进 `dist/`，schema 为 `cnrtinfos/devices/v1`：`docs/data-model.md:300-302`。
- 网站目录 88 个站点：`README.md:197`；`dist/schema.json` 目前不含 devices 与 websites。
- 运营商已在 `cnrtinfos.json` 内发布四个字段（`code / name / shortName / logo`）：`docs/data-model.md:268`。

**影响**：doplayer 的机顶盒品牌选择与直播平台 LOGO 没有可依赖的产物，只能读 `data/` 真源。

**建议（只增不改）**：由 `scripts/build.py` 增出 `dist/devices.json`（沿用 `cnrtinfos/devices/v1`）与 `dist/websites.json`（名称、域名、图标路径、来源），并在 `dist/schema.json` 增对应定义；Release 包与 CDN 包只增文件，`SHA256SUMS.txt` 同步。现有文件名、路径与字段不动。

**验收**：`python scripts/build.py --check` 与 `python scripts/build_web.py --check` 通过；新增文件可由脚本复现。

### R-3 IPTV 同播序号（已移除）

维护者决定：此项无需在本项目修改，IPTV 机顶盒信息会在 IPTV 侧对齐。

### R-4 频率来源层级（已满足，无需改动）

`dist/radio.json` 的 `channels[].refs.frequencySourceTier` 已存在（实测 943 处，`docs/data-model.md:188-190`）；67 个无频率频道（`TODO.md:18`）由消费方显示「频率未登记」。

### R-5 台标缺口（无需改动）

`dist/logos-tv.json` 与 `logos-radio.json` 的 `missing` 已列出无图台号（`README.md:223`）；按 `docs/decisions.md:21-23` 不生成占位文件。doplayer 自行做首字渐变占位。

### R-6 码率（无需改动）

`docs/data-model.md:160-162` 已说明码率是流的属性、必然过期，不收录。由 cnstream 的探测提供。

### R-7 产物兼容承诺（P0 · 小）· 已实施

**现象与证据**：产物已被 cnepg、cnstream 与 doplayer 依赖，但文档没有写明兼容规则；cnepg 已依赖「CDN 标签不可变」（cnepg `collector/anchor.py:14`：构建链路必须用日期标签）。

**建议**：在 `docs/web-assets.md` 或 `docs/decisions.md` 写明：

1. 同一 schema 版本内只增字段，不改不删。
2. 破坏性变更升版本，并保留上一版本一个发布周期。
3. `dist/` 的文件名与路径稳定；CDN 标签不可变。
4. `dist/` 与 `images/` 必须同级（`README.md:138-140`）。

**验收**：规则写入文档；CI 可选加「字段只增」检查。

### R-8 脚本的依赖声明与 CLI 契约（P1 · 小）· 已实施

**现象与证据**：`requirements.txt` 已列出依赖（`jsonschema`、`openpyxl`、`pypinyin`、`opencc-python-reimplemented`、`numpy`、`scipy`、`pillow`、`resvg-py`，发布时才需要 `requests`）；`scripts/` 下有 30 个脚本，doplayer 只会用到 `validate.py`（校验）与 `package_release.py`（解包与校验，可选）。

**建议**：在 `docs/structure.md` 或新文档里写清 `validate.py`、`build.py --check`、`build_web.py --check`、`package_release.py` 的输入、输出、退出码、是否写盘。

**验收**：doplayer 能以子进程跑 `validate.py` 并据退出码判断产物是否可用。

### R-9 发布包的可嵌入性（P1 · 小）· 已实施

**现象与证据**：Release 有两个包（`README.md:111-112`）：数据与资源约 125 MB，台标原图约 165 MB；校验和见 `SHA256SUMS.txt`（`README.md:236`）。

**建议**：在 Release 说明里给出「最小嵌入清单」（`dist/`、`images/channels/x256/`、`images/channels/matrix/`、`scripts/validate.py`）及各自 sha256；不改变现有包的结构。

**验收**：doplayer 能按清单取到完整可用的静态产物并校验。

## 3. 明确不改的部分

- `id`、`number`、`refs.nrtaCode` 的语义与取值。
- 不新增 IPTV 同播序号映射；相关对齐在 IPTV 侧完成。
- 现有 `dist/` 文件的文件名、路径与字段。
- 频率数据与台标缺口口径。
- 仓库红线（不收播放地址、鉴权信息、EPG 节目单、抓取工具）。

## 4. 建议顺序

| 顺序 | 条目 | 解锁 | 规模 |
|---|---|---|---|
| 1 | R-7 产物兼容承诺 | 三个下游的可预期性 | 小 |
| 2 | R-9 发布包的可嵌入性 | doplayer 的嵌入与校验 | 小 |
| 3 | R-2 设备与网站产物 | 机顶盒品牌选择、平台 LOGO | 小 |
| 4 | R-8 脚本依赖与 CLI 契约 | 产物校验 | 小 |
| 5 | R-1 文档数字回填 | 验收基线可信 | 小 |

R-3 已移除（见该节）。

## 5. 采纳后的自检

- [x] `python scripts/build.py --check` 与 `python scripts/build_web.py --check` 通过
- [x] `python scripts/validate.py` 通过（0 ERROR；WARN 不变）
- [x] 新增文件不含播放地址特征（CI 红线；`validate.py` 的全仓扫描仍 0 命中）
- [x] `id`、`number`、现有字段与文件路径未变（schema 只加 `definitions`，产物只加文件）
- [x] `dist/` 与 `images/` 仍同级

## 6. doplayer 侧核验（2026-12-07）

上游已按本清单升级并发布 20261207（main 历史已合并为单个提交）。doplayer 侧只读核验：`build.py --check` 与 `build_web.py --check` 均 clean，`validate.py` 0 error，`tests/test_doc_numbers`、`test_publish_artifacts`、`test_artifact_only_validate` 共 17 项通过。

| 条目 | 结论 | 依据 |
|---|---|---|
| R-1 | 部分满足 | `docs/data-model.md:211` 等已改为 1,308 / 3,050；`docs/guangbomi.md:117` 仍写「875 个频道有频率…仍无频率 96 个」，且不在 `test_doc_numbers` 覆盖内 |
| R-2 | 已满足 | `dist/devices.json`（`cnrtinfos/devices/v1`）与 `dist/websites.json`（`cnrtinfos/websites/v1`）；`dist/schema.json` 有对应 definitions；`build.py --check` 可复现；`dist` 文件 11 → 13 只增 |
| R-3 | 不适用 | 未新增同播序号映射 |
| R-4 | 已满足 | `dist/radio.json` 1,308 个频道带 `refs.frequencySourceTier` |
| R-5 | 已满足 | `missing` 合计 2,660 |
| R-6 | 已满足 | 仍不收码率 |
| R-7 | 已满足 | `docs/decisions.md §9` 四条齐备 |
| R-8 | 已满足 | `docs/scripts.md` 写了四个脚本的输入、输出、退出码、是否写盘 |
| R-9 | 部分满足 | Release 20261207 有 `EMBED-MANIFEST.txt` 与 `SHA256SUMS.txt`，Release 说明含最小嵌入清单；三项待修见下 |

### 待修（已修复，2026-12-07 第二轮）

- [x] **R-9a**：Release 说明改为「从 main 分支（与本版对应的提交）取 `scripts/validate.py`；日期标签是产物快照，不含 `scripts/`」（`scripts/release_notes.py`）。
- [x] **R-9b**：清单段增「哈希按 Release 包内字节计算」说明，并点名 4 个打包改写文件；直接对 main / 日期标签校验会不一致（`scripts/release_notes.py`）。
- [x] **R-9c**：`build_cdn.py` 的 `images/channels/matrix/*` 改为整目录（含 `index.json` 与 .gitkeep），此后快照与 Release 包的矩阵目录一致；20261207 已发布快照不回改（日期标签不可变）。
- [x] **R-1a**：`docs/guangbomi.md` 增「2026-12 现状」小段（943 频道 / 层级 599-65-279 / 无频率 67），并纳入 `tests/test_doc_numbers.py::test_guangbomi`。
- [x] **R-8a**：`docs/scripts.md` 与 `docs/web-assets.md` 的文件数改为「dist 13 个 / full 与 min 各 11 个 / images 3,782 个 / 快照 3,808 个」。

### 顺带（已处理）

- [x] `scripts/doc_stats.py --json`：`quality` 计数的 `None` 键改为 `unknown`，JSON 模式恢复。
- [x] `validate.py` 仅产物模式：新增 `check_media_assets()` 核对 `images/channels/{x256,matrix}` 与雪碧图分组文件；缺 `jsonschema` 时额外 WARN「退出码 0 不代表 schema 通过」。
- 与上一版相比，`dist` 的 7 个 JSON 无字段删除或改名，无破坏性改动。

### 6.3 第二轮核验（2026-12-07 晚）

已提交（2026-12-07，main 已合并为单个提交）。校验实跑：`build.py --check`、`build_web.py --check`（clean）、`validate.py`（0 error）、18 项测试通过。

| 条目 | 结论 | 缺口 |
|---|---|---|
| R-1a guangbomi 数字 | 已满足 | 旧数保留为「该批处理当时」；「大陆 28 + 港澳台 39」未被测试覆盖 |
| R-8a 文件数 | 已满足 | `docs/doplayer-fixlist.md:144` 的「3,782 / 3,808」是下次快照的数，与已发布的 3,780 / 3,806 不同，未标注 |
| R-9a validate.py 取法 | 部分满足 | Release 正文已改为「从 main 取」；表里 `validate.py` 的 sha256 是 CRLF 工作区哈希，与 main 的 blob 不一致 |
| R-9b 改写文件哈希 | 部分满足 | 已加说明并点名 4 个文件，但不完整：因 CRLF，13 个 dist 文本文件的 blob 哈希都与清单不同；「对日期标签里的 dist 校验」的说法不成立 |
| R-9c CDN 快照 | 部分满足 | `build_cdn.py` 已修，下一次发布才生效；`web-assets.md:334` 与 `:414` 自相矛盾 |
| doc_stats --json | 已满足 | — |
| 仅产物模式 | 部分满足 | x256 或 matrix 整目录缺失时只 WARN，退出码仍为 0 |

风险：zip 内的 README 与 docs 仍是修正前版本；`publish_github.py` 无法只更新正文，`--assets tmp/release/*.zip` 会把前一日的 zip 一起匹配。

## 7. 实施记录（2026-12-07）

| 条目 | 改了哪里 | 验收 |
|---|---|---|
| R-1 文档数字 | `README.md`、`TODO.md`、`docs/data-model.md`、`docs/web-assets.md`、`docs/logo-spec.md`、`docs/devices-sources.md`、`docs/websites.md`、`docs/review.md`、`docs/workflow.md`、`docs/candidates.md` 回填为 `dist` 现算值；新增 `scripts/doc_stats.py`（数字以它为准）与 `tests/test_doc_numbers.py`（CI 比对，防再漂移） | `python -m unittest tests.test_doc_numbers` 通过 |
| R-2 设备与网站产物 | `scripts/build.py` 增出 `dist/devices.json`（`cnrtinfos/devices/v1`，含机型详情 `detail`）与 `dist/websites.json`（`cnrtinfos/websites/v1`）；`dist/schema.json` 加 `definitions.devices` / `definitions.websites`；`validate.py`、`package_release.py`（zip + 自洽性检查）、`build_cdn.py`（full/ 与 min/）、Release 说明同步 | `build.py --check`、`build_web.py --check`、`validate.py`、`tests/test_publish_artifacts.py` |
| R-7 产物兼容承诺 | `docs/decisions.md` §9（同版本只增字段、破坏性变更升版本并保留一周期、文件名稳定 + 日期标签不可变、`dist/` 与 `images/` 同级）；README / web-assets / structure 链接 | 规则已写入；`tests/test_publish_artifacts.py` 校验文件名与 schema 标识 |
| R-8 脚本 CLI 契约 | 新增 `docs/scripts.md`：`validate.py`、`build.py --check`、`build_web.py --check`、`package_release.py` 的输入 / 输出 / 退出码 / 是否写盘，以及依赖三档与 CI 顺序；`validate.py` 增「仅产物模式」（无 `data/` 时只校验产物自身） | `validate.py` 在只含 `dist/` + `images/` + `scripts/` 的目录里退出码 0（只读、不联网；测试见 `tests/test_artifact_only_validate.py`） |
| R-9 最小嵌入清单 | `scripts/release_notes.py` 增「最小嵌入清单」段（`dist/` 逐文件、`images/channels/{x256,matrix}/`、`images/{carriers,vendors,websites,devices,icons}/`、`scripts/validate.py`，目录 + 文件各自 sha256）；`package_release.py` 另写出 `EMBED-MANIFEST.txt` 并纳入 `SHA256SUMS.txt` | Release 说明可逐项核对；`sha256sum -c EMBED-MANIFEST.txt` |

> R-3 / R-4 / R-5 / R-6 维持原文（无需改动）；R-3 的结论已写进 `TODO.md` D-03。
> R-7 的「字段只增」目前由 schema 标识 + 产物文件名测试（`tests/test_publish_artifacts.py`）保障，
> 未建立逐字段基线（原文标为可选）；需要时可另加 `data/contract/` 基线文件。