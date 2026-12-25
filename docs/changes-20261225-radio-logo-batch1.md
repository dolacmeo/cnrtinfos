# 2026-12-25 变动说明（广播台标第一批：候选回源 18 张）

> 范围：`tmp/cnstream-radio-logogap-20261225/radio-logo-gap.tsv` 的 540 个有锚点缺台标频道里，先处理带 `logoCandidate` / `logoSource` 线索的 79 个。
> 结果：补广播台标 18 张（15 张独立 + 3 张同台共用）；台标 raw 1,979 → 1,997（广播 714 → 732），无台标 2,562 → 2,544，覆盖率 43.58% → 43.98%。

## 一、候选来源

- `cnstream-radio-v0.3.2.m3u` 的 814 条 `tvg-logo` 全部是 cnrtinfos 现有 x256 的公开 URL（577 个台号，文件都在），**没有给缺标频道新增可用图**；810 条 `tvg-logo` 为空。
- 可用线索来自 `radio-logo-gap.tsv` 的 `logo_candidate` / `logo_source` 列（79 个：73 个 logoCandidate + 6 个 logoSource）。
- 下载：26 个拿到图（其中 2100001008、4100001001 是 GitHub 原链接失败后改用 raw 重试成功）；53 个未下载（51 个 radio.0472.org 被 Cloudflare 403、3306001004 404、3700001017 的 `logoCandidate` 是无效值 `h`）。

## 二、判定（逐张下载 + 本地 qwen4:35b-a3b 读图）

| 判定 | 数 | 说明 |
|---|---:|---|
| accept | 15 | 文字/图形与频道名一致，内容宽 ≥100px |
| accept_shared | 3 | 与同台已有广播台标同 sha（同台多频道共用），登记 logo-shared |
| reject_tv | 6 | 与现有电视台标同图（或 qwen4 读为电视台名）：2107001001→2107000001 锦州新闻综合频道、3504001001→3504000001 三明综合频道、3604001001→3604000001 九江新闻综合频道、3605001001→3605000001 新余新闻综合频道、2100001008→2100000006 辽宁生活频道、4100001001 河南卫视 |
| reject_small | 2 | 0000001026 华语环球广播 80×79、5001541001 开州之声 85×74，内容宽<100px |
| pending | 53 | 下载未成（Cloudflare 等），下一批再走浏览器/人工 |

逐条见 `data/channels/candidates/radio-logo-review-20261225.tsv`（79 行；含 qwen4 原文与 decision）。

## 三、入库（18 张）

| 台号 | 频道 | logoSource | 判定 |
|---|---|---|---|
| 0000001027 | 英语环球广播 | https://live.fanmingming.com/radio/chinaplusradio.png | qwen4 读图「CHINA PLUS RADIO」（英语环球广播的官方英文名，已在其 aliases 中） |
| 0000001031 | 世界华声广播 | https://live.fanmingming.com/radio/世界华声.png | qwen4 读图「世界华声」一致 |
| 0000001032 | 欢乐调频 | https://live.fanmingming.com/radio/欢乐调频.png | qwen4 读图无文字；来源文件名与频道名一致 |
| 0000001033 | HIT FM | https://live.fanmingming.com/radio/hitfm联播网.png | qwen4 读图「hit FM」一致 |
| 2100001011 | 辽宁之声 | https://live.fanmingming.com/radio/辽宁之声.png | qwen4 读图「辽宁之声」一致 |
| 3300001018 | 浙江音乐调频·动听广播 | https://live.fanmingming.com/radio/动听968.png | qwen4 读图无文字；来源文件名「动听968」 |
| 3400001011 | 安徽之声 | https://live.fanmingming.com/radio/安徽之声.png | qwen4 读图「安徽之声」一致 |
| 3400001012 | 安徽旅游广播·高速之声 | https://live.fanmingming.com/radio/安徽高速之声.png | qwen4 读图「高速之声」一致 |
| 3400001014 | 安徽故事广播 | https://live.fanmingming.com/radio/安徽故事广播.png | qwen4 读图「故事广播」一致 |
| 4400001019 | 深圳飞扬广播 | https://live.fanmingming.com/radio/深圳飞扬971.png | qwen4 读图「飞扬 FM 97.1」一致 |
| 4500001017 | 广西经济广播·女主播电台 | https://live.fanmingming.com/radio/广西女主播.png | qwen4 读图「FM970」一致 |
| 5100001017 | 四川综合广播四川之声 | https://live.fanmingming.com/radio/四川之声.png | qwen4 读图「四川之声」一致 |
| 5200001007 | 贵州故事广播 | https://live.fanmingming.com/radio/贵州故事广播.png | qwen4 读图「90.3 FM 贵州故事广播」一致 |
| 5200001008 | 贵州都市广播 | https://live.fanmingming.com/radio/贵州都市广播.png | qwen4 读图「V FM106.2」一致 |
| 6100001013 | 陕西青少广播·好听广播 | https://live.fanmingming.com/radio/好听1055.png | qwen4 读图无文字；来源文件名「好听1055」 |
| 2300001011 | 黑龙江老年少儿广播·爱家调频 | https://live.fanmingming.com/radio/黑龙江老年少儿广播.png | 与 2300001007 黑龙江老年少儿广播 raw 同 sha；同台多频道共用 → logo-shared |
| 3400001013 | 安徽戏曲广播·动听广播 | https://live.fanmingming.com/radio/安徽戏曲广播.png | 与 3400001008 安徽戏曲广播 raw 同 sha；同台多频道共用 → logo-shared |
| 6100001011 | 陕西经济广播·896汽车调频 | https://live.fanmingming.com/radio/陕西经济广播.png | 与 6100001002 陕西经济广播 raw 同 sha；同台多频道共用 → logo-shared |

- 18 张原样复制到 `images/channels/raw/<台号>.png`；`build_logos.py x256 --only ...` 生成 x256 PNG+WebP，`build_logos.py sprite` 重建雪碧图（18 张雪碧图每张的格数随之变）；`build_web.py` 重建。
- 每条 `refs.logoSource` 写候选 URL，`refs.logoSourceTier=3`，`refs.logoCheck` 记 `原样复制；宽x高 content 宽x高`，`refs.logoSourceEvidence` 记 `2026-12-25 候选回源：<url>；qwen4 读图：…`。
- 3 组同台共用加入 `data/channels/logo-shared.tsv`：2300001011,2300001007（黑龙江老年少儿广播）、3400001013,3400001008（安徽戏曲广播）、6100001011,6100001002（陕西经济广播）。

## 四、校验

- `python scripts/validate.py`：0 error / 70 warning；`build.py --check`、`build_web.py --check`、`gen_aliases.py --check`、`gen_ids.py --audit` clean；80 项单测通过。
