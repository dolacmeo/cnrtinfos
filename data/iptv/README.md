# 境内 IPTV 与专有频道名录

> 频道记录仍在 `data/channels/channels.json`，本目录是这些频道的**名录视图**：`channels.tsv` 逐条列出，`refs.iptv` 是记录上的标记。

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
