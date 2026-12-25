# 脚本 CLI 契约

> 面向把本仓库产物当输入的下游（cnepg / cnstream / doplayer）：哪些脚本能被当子进程调用、
> 读什么、写什么、退出码含义。仓库自有脚本的完整清单见 `scripts/`；口径见 [decisions.md](decisions.md)。

## 一、依赖

依赖声明在根目录 `requirements.txt`，分三档：

| 档 | 依赖 | 谁需要 |
|---|---|---|
| 校验 | `jsonschema` | `scripts/validate.py`（缺包时只告警跳过 schema 校验） |
| 构建 | `openpyxl` `pypinyin` `opencc-python-reimplemented` `numpy` `scipy` `pillow` `resvg-py` | `scripts/build.py`、`build_web.py`、`build_logos.py` 与各 `gen_*.py` |
| 发布 | `requests` | `scripts/publish_github.py`，缺省不影响构建与校验 |

```bash
pip install -r requirements.txt
```

统一约定：

- 全部脚本用仓库根为工作目录即可运行（脚本内部按自身位置解析路径）：`python scripts/<name>.py`；
- 退出码 **0 = 成功，1 = 失败**，不返回其他码；
- 输出只走 stdout / stderr（中文），不写机器可读的 JSON；要机器可读就自己读 `dist/`；
- 带 `--check` 的脚本**不写盘**，只比对「提交物」与「重算结果」，不一致退出 1；
- 除 `--check` 与 `--dry-run` 外，构建脚本会**整文件覆盖**自己的产物；不写别的文件。

## 二、下游可直接调用的四个脚本

| 脚本 | 读 | 写 | 退出码 |
|---|---|---|---|
| `scripts/validate.py` | `dist/`、`data/`、`images/`、`web/`（全仓扫描流地址特征） | **不写盘** | 0 = 无 ERROR；1 = 有 ERROR（WARN 只提示，不阻塞） |
| `scripts/build.py` | `data/channels/`、`data/provider/`、`data/devices/`、`data/websites/`、`data/cnnrta/`、`images/channels/raw/` | `dist/cnrtinfos.json`、`channels.min.json`、`schema.json`、`devices.json`、`websites.json` | 0 = 成功；`--check` 下 0 = 一致，1 = 有文件不一致 |
| `scripts/build_web.py` | `dist/cnrtinfos.json`（须先跑 `build.py`）、`images/`、`web/`、`data/websites/`、`data/devices/brands.json` | `dist/tv.json`、`radio.json`、`logos-tv.json`、`logos-radio.json`、`cnrtinfos.css`、`cnrtinfos.js`、`cnrtinfos.min.css`、`cnrtinfos.min.js` | 0 = 成功；缺 `dist/cnrtinfos.json` 或 `--check` 不一致时 1 |
| `scripts/package_release.py` | `dist/`、`images/`、`web/`、`docs/`、`README.md`、`LICENSE`、`DISCLAIMER.md` | `tmp/release/` 下两个 zip、`RELEASE_NOTES.md`、`SHA256SUMS.txt`、`EMBED-MANIFEST.txt` | 0 = 成功；缺 Web 产物或压缩包自洽性检查失败时 1 |

### 1. `validate.py`

无参数。校验 schema、台号 / id 契约、分类与号段、台标文件、频率、设备与网站数据，
以及 `dist/devices.json` / `dist/websites.json` 与 `dist/schema.json` 的 `definitions` 是否对得上。
下游把它当**产物可用性门禁**：退出码 0 即 `dist/` + `images/` 与真源一致、可直接嵌入。

**仅产物模式**：目录里没有 `data/` 时（只嵌入了 `dist/` + `images/` + `scripts/`），
自动跳过快照 / 沿革 / 设备 / 网站真源的一致性检查，只校验产物自身，并打一条 WARN；
CI 与仓库内运行时 `data/` 都在，行为不变。台标 `raw/` 不在嵌入目录里时同样只出 WARN，不影响退出码。

### 2. `build.py`

```bash
python scripts/build.py                 # 重建全部 dist 产物
python scripts/build.py --check         # 只比对（CI 用），不写盘
python scripts/build.py --date 2026-12-25   # 固定 generatedAt
```

`--date` 缺省时沿用已提交 `dist/cnrtinfos.json` 的 `generatedAt`，因此**重建不会改变产物日期**；
`--check` 逐个文件打印 `OK` / `DIFF`，末尾一行 `check done: clean` 或 `N file(s) differ`。

### 3. `build_web.py`

```bash
python scripts/build_web.py             # 重建分媒体数据、台标索引与 CSS / JS
python scripts/build_web.py --check     # 只比对（CI 用），不写盘
```

必须**先**跑 `build.py`：脚本读 `dist/cnrtinfos.json`，缺失时直接退出 1。

### 4. `package_release.py`

```bash
python scripts/package_release.py --version 20261225
python scripts/package_release.py --version 20261225 --out tmp/release
python scripts/package_release.py --version 20261225 --since <上一版 main 提交>
```

`--since` 给出上一版在 main 上的提交时，Release 说明的「本版变化」会列出该提交之后的 main 提交标题；
缺省时写「未提供 --since」，不臆造变化列表。

生成 `tmp/release/cnrtinfos-<版本>.zip`、`cnrtinfos-logos-<版本>.zip`、`RELEASE_NOTES.md`、
`SHA256SUMS.txt`、`EMBED-MANIFEST.txt`。打包后会自查压缩包内路径能否解析（样式表、台标索引、
设备 LOGO 与机型图、网站图标），失败退出 1。`EMBED-MANIFEST.txt` 是逐文件 sha256，可 `sha256sum -c` 校验。

## 三、其余脚本

| 脚本 | 作用 | 写盘 |
|---|---|---|
| `scripts/selfcheck_imports.py` | 逐个导入 `scripts/*.py`，查依赖缺失（CI 第一步） | 否 |
| `scripts/gen_ids.py --audit` | 校验 id 是否符合 [id-spec.md](id-spec.md) | 否 |
| `scripts/gen_cnnrta.py --check` | 名录快照与 `data/cnnrta/raw/` 原件一致 | 否 |
| `scripts/gen_broadcasters.py --check` | 播出机构表与快照一致 | 否 |
| `scripts/gen_nrta_code.py --check` | `refs.nrtaCode` 与快照一致 | 否 |
| `scripts/gen_frequencies.py --check` | 频率 TSV 与 `channels.json` 一致；只允许 `data/channels/candidates/frequency-tsv-drift.tsv` 中已登记的台号 | 否 |
| `scripts/gen_frequency_verify.py --check` | 频率弱来源清单与 `channels.json` 现算一致 | 否 |
| `scripts/gen_review.py --check` | 审核台类目 / id / 状态键对账 | 否 |
| `scripts/build_logos.py verify` | 台标 refine / x256 规格校验 | 否 |
| `scripts/check_verified.py` | 人工核验单（`data/verified/manifest.tsv`）未被越权改动 | 否（`--seal` 需另跑） |
| `scripts/doc_stats.py` | 打印文档要用的权威统计（数字以它为准） | 否 |
| `scripts/release_notes.py` | 发布说明生成（被 `package_release.py` / `build_cdn.py` 调用） | 否 |
| `scripts/build_cdn.py` | 生成自包含产物快照（full/ + min/ + images/），打日期标签与 `latest`（仅 `--push` 时推送） | `tmp/payload/` |
| `scripts/publish_github.py` | 上传 GitHub Release（需 `GITHUB_TOKEN`） | 联网 |

`build_cdn.py` 读 `dist/` 的 13 个文件，产出 full/ 与 min/ 各 11 个（含 `devices.json` / `websites.json`）
与 `images/`，写 `tmp/payload/`；缺 Web 产物时退出 1，只有加 `--push` 才推日期标签与 `latest`（不保留远端分支）：

```bash
python scripts/build_cdn.py --version 20261225 --ref main            # 只生成 tmp/payload
python scripts/build_cdn.py --version 20261225 --ref main --push     # 打标签并推送
python scripts/build_cdn.py --version 20261225 --ref main --push --since <上一版 main 提交>
python scripts/build_cdn.py --version 20261225 --ref main --no-images  # 只放数据与样式表
```

CI 依次跑：`selfcheck_imports.py` → `gen_ids.py --audit` → `gen_cnnrta.py --check` →
`gen_broadcasters.py --check` → `gen_nrta_code.py --check` → `gen_aliases.py --check` →
`gen_frequencies.py --check` → `gen_frequency_verify.py --check` → `build.py --check` →
`build_web.py --check` → `validate.py` → `check_verified.py` → `gen_review.py --check` → `build_logos.py verify` → 单元测试
（含 `test_publish_artifacts`、`test_doc_numbers`、`test_artifact_only_validate`）。

## 四、一个最小示例

```bash
# 下游（doplayer）以子进程校验一份解压后的产物
python scripts/validate.py
if [ $? -ne 0 ]; then echo '产物不可用'; exit 1; fi
```

`validate.py` 只读、不联网、不写盘，可安全地在解压目录里跑（`scripts/` 需与 `dist/`、`images/` 同级）。
