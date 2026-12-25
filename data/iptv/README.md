# 境内 IPTV 与专有频道名录

> 频道记录仍在 `data/channels/channels.json`，本目录是这些频道的**名录视图**：`channels.tsv` 逐条列出，`refs.iptv` 是记录上的标记。

本目录还有运营方名录 `operators.tsv`（主体、角色、官网、一手依据 URL 与原文摘录、层级、核验日期）与检索原件 `research/20261224/`；
汇总说明见 [docs/iptv-sources.md](../../docs/iptv-sources.md)。

## 口径

收录不在广电总局名录里、由以下方式播出的频道：

| kind | 含义 |
|---|---|
| IPTV专有 | 电信 / 联通 / 移动 IPTV 专有频道 |
| 轮播 | IPTV 或有线上的轮播频道（NewTV、DOX、咪咕虚拟直播等） |
| 互动电视 | 有线双向互动电视专有（SiTV、华数「看吧」） |
| 有线专有轮播 | 有线网络专有轮播 |
| 融媒自办 | 融媒体中心 / 播出机构自办、不在许可名录的频道（慢直播、影院轮播、导视） |
| 4K轮播 / 电影轮播 | 4K 或电影轮播 |
| 移动电视 | 移动电视；总局移动电视名录在册的标 `nrtaListed=yes` |

总局批准的频道不进这个名录，包括历史版本《付费频道名录》在册的。

## 字段

`number` `id` `name` `kind` `operator` `nrtaListed` `evidence` `firstSeen` `note`。`evidence` 记台标实拍帧号或证据分级；`note` 记源清单与备注。

`operators.tsv` 的 `operator` 列与 `channels.tsv` 的 `operator` 列一一对应，另含品牌方 / 牌照方 / 传输方等关联主体行（`relation` 列区分）。

## 与 channels.json 的关系

- `refs.iptv` = `{kind, operator[, nrtaListed][, note]}`，是唯一标记；改数据改 `channels.json`，本 TSV 随之更新。
- 900 段的 `category=paid` 是号段约束，真实属性看 `refs.iptv.kind`。

## 红线

本目录不放播放地址。实拍截图只作台标证据，帧号写在 `evidence` 里。

## 台标（2026-12-24）

18 个新频道的台标已全部入 `images/channels/raw/<台号>.png`：

- NewTV 六个（0000000971-0976）：5 张来自 `D:\Downloads\iptv-main\logo\NEWTV`，1 张来自 CCSH/IPTV。
- 漠河综合（2327010001）：vircloud/TVLogo。
- 安徽导视（3400000900）、河北4K（1300000900）：省台标志，取自仓库内已有台标。
- 华数电影（3301000907）：CCSH/IPTV 的华数品牌标。
- 唯心電視台（7100000049）：CCSH/IPTV。
- 津南一套、无锡移动电视、苏州4K、济南历下融媒1-4：维护者从抓帧截图裁切。

x256 与雪碧图已生成，`refs.logoSource` 已逐条记录。本批变动逐条见 [docs/changes-20261224.md](../../docs/changes-20261224.md)。抓帧原始素材在 `tmp/cnstream-noanchor-20261224/shots/`（含播放地址，不入库）。

## 第二批：IPTV 轮播频道台标（2026-12-24 晚）

71 条新频道 + 4 张已有频道补图（大健康、萌宠TV、淘剧场、淘电影），台标来自 `D:\Downloads\iptv-main\logo` 的 `NEWTV/`、`iHOT/`、`CIBN/`、`IPTV/`，
逐张与上游 `atsushi444/iptv` 比对 sha256 一致后原样入 `images/channels/raw/<台号>.png`，`refs.logoSource` 记上游 raw 链接、`logoSourceTier=3`。

- 台号：三位编号 001–999 全部可用（不分 800 / 900 段）。NewTV 续 `0000000977`–`0996`，iHOT `0000000038`–`0066`，CIBN `0000000067`–`0086`，北京 IPTV `1100000015`–`0016`。
- id：品牌-拼音首字母（`newtv-dzdy.cn` / `ihot-adj.cn` / `cibn-jlp.cn` / `bjiptv-tyl.cn`），逐条写进 `data/channels/id-pinned.txt`。
- 名称不含分辨率，带分辨率的写法进别名（27 条）。
- 官方渠道查无这些轮播频道的名录（2026-12-24 逐入口检索），运营主体查实；`refs.operatorSource` / `refs.operatorQuote` 留一手依据，`refs.sourceListRefs` 列源清单。
- 口径与逐条变动见 [docs/decisions.md](../../docs/decisions.md) §11.1 与 [docs/changes-20261224-iptv-logos.md](../../docs/changes-20261224-iptv-logos.md)。

## 第三批：cnstream 台标 / 锚点缺口（2026-12-25）

新增 1 条：`0000000997` NewTV黑莓动画（轮播，中国IPTV），台标取聚合站透明底版，与流内抓帧台标一致；官方渠道查无频道名录，检索原件 `research/20261225/R1-newtv-heimei.md`。
同批另新增 2 条中央普通频道（CGTN Global Biz、China en Vivo，不进本名录）并补台标 6 张，逐条见 [docs/changes-20261225-cnstream-logogap.md](../../docs/changes-20261225-cnstream-logogap.md)。
