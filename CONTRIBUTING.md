# 贡献指南

## 可以贡献什么

| 类型 | 要求 |
|---|---|
| 新增频道 | 附广电总局名录页、公告链接或省级广电局公示截图；给出机构、层级、区划、类型（电视/广播） |
| 频道改名 / 停播 / 合并 | 暂不收录时间线；请在 Issue 附公告链接与生效日期 |
| 台标 | 原始尺寸、PNG、透明底优先；文件名必须等于台号；附来源链接 |
| 广播频率 | 附台站页面或官方节目表，格式 `FM 94.5` / `AM 828` |
| 设备品牌 | 品牌名、型号、官网链接；LOGO 同名 PNG |
| 纠错 | 说明错在哪、正确值、依据 |

## 提交流程

1. Fork → 新建分支 `feat/<台号>-<简述>`
2. 改数据（只改 `data/` 下的真源：`data/channels/`、`data/devices/`、`data/websites/`；`dist/` 是 `scripts/build.py` 的产物，含 2026-12 新增的 `devices.json` / `websites.json`）；新增频道用 `python scripts/gen_ids.py --suggest "频道名" --gb 区划码` 取 id，不要手拼
3. 本地重建 + 校验：

```bash
python scripts/build.py          # 重建 dist（含 devices.json / websites.json）
python scripts/build_web.py      # 重建分媒体数据、台标索引与 CSS / JS
python scripts/gen_frequencies.py --check       # 频率 TSV 与 channels.json（只允许已登记漂移）
python scripts/gen_frequency_verify.py --check  # 频率弱来源清单可复现
python scripts/validate.py       # 契约校验；退出码 0 = 通过
python scripts/doc_stats.py      # 文档统计数字以它为准（改了数据记得回填 docs）
```

4. 提 PR，说明「改了什么、依据是什么」；改了统计数字的，同一次 PR 里回填 `README.md` / `TODO.md` / `docs/`（跑 `python scripts/doc_stats.py` 现算）

## 硬性规则（CI 会拦）

- 任何文件不得出现 `.m3u8` / `.flv` / `.ts?url=` 等流地址特征；
- 台号必须 10 位数字且全局唯一；前 6 位是合法区划码（含港澳台 `710000` / `810000` / `820000`），第 7 位与 `mediaType` 一致；
- `id` 必须是域名式小写串（`<slug>.cn`）且唯一；
- `category` 必须在对应 `mediaType` 的枚举内（电视 13 类 / 广播 14 类），且与台号编号段自洽（800 购物 / 900 付费）；
- `images/channels/raw/<台号>.png` 的文件名与台号一致，且必须是真 PNG；
- `dist/` 必须能由 `python scripts/build.py --check` 与 `python scripts/build_web.py --check` 复现；
- 发布物只增不改：同一 schema 版本不改不删字段、不改 `dist/` 文件名，破坏性变更升版本（见 [docs/decisions.md](docs/decisions.md) §9）；

## 不做的事

- 不接收直播源、播放地址、账号密码；
- 不接收破解工具、抓包脚本；
- 不接收未经证实的“听说改版”；

## 命名与格式

- 文件名一律 UTF-8，不含空格；
- JSON 缩进 2 空格，UTF-8 无 BOM，中文不转义；
- 日期一律 `YYYY-MM-DD`。
