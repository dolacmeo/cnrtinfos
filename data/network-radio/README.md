# 网络电台名录（2026-12-25）

> 与 [data/iptv](../iptv/README.md) 同一套分类做法：**频道记录仍在 `data/channels/channels.json`，本目录是这些频道的名录视图**；记录上的 `refs.networkRadio` 是唯一标记。

## 口径

- 网络电台 = 只在网络传播、没有广电播出机构/频率依据的电台（网络音乐台、个人电台等）。与「总局批准的广播频道 / 地方实际存在的广播频道」不是一类，单独一类。
- 本批从 `tmp/cnstream-radio-logogap-20261225/radio-no-anchor.tsv` 的 187 个无锚点清单名中复核 16 条网络电台：归并为 **14 个锚点**（同台的多种写法归一个锚点、写法进 `aliases`），台号 `0000001036`–`0000001049`，`level=central`（无行政区划，归中央普通段），id 已逐条写进 `data/channels/id-pinned.txt`。
- 来源逐条查证，见本目录 `channels.tsv` 的 `evidence` 列与 `data/channels/candidates/radio-network.tsv` 的 `evidence_url` 列。

## 字段

`number` `id` `name` `kind` `operator` `evidence` `firstSeen` `note`

- `kind`：网络电台
- `operator`：未核（未查得运营主体）
- `evidence`：2026-12-25 逐条来源查证摘要
