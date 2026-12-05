# 频道沿革数据源与收录规则

> 配套 [data-model.md](data-model.md) 的 `data/channels/history.json`。每条事件必须有信源；没有 `sourceUrl` 不收录。

## 一、来源层级

| 层级 | 来源 | 用途 |
|---|---|---|
| 1 | 广电总局公告公示 `col113`、总局“地级以上广播电视播出机构及频道频率名录”月度快照、省级广电局行政许可 / 频道管理 / 公告公示、台站官网或官方公众号 | 可直接支撑 `verified` |
| 2 | 《中国广播电视年鉴》、总局统计公报、地方政府公报、省局年度报告 | 可支撑 `verified`，最好再有一条 1 级来源 |
| 3 | 广播迷 `/news/radio`、`/news/jiemu`、百科、社区帖 | 只作 `candidate` 线索 |

## 二、发现事件的入口

1. **总局公告公示**：频道开播 / 停播 / 调整 / 更名的总局批复、公告；
2. **名录快照 diff**：对比相邻月份 `data/cnnrta/` 的频道清单，发现新增 / 消失 / 改名；diff 只用于发现，必须回源公告才能升 `verified`；
3. **省级广电局**：频道调整批复、播出机构变更、行政许可结果；
4. **台站官网 / 官方公众号**：开播、停播、改版、搬迁、频率调整公告；
5. **广播迷**：`data/channels/candidates/guangbomi-changes.tsv` 的 86 条线索，只作层级 3。

## 三、每条事件的最小字段

`eventId`、`channelId`、`channelName`、`type`、`effectiveDate` / `announcedAt` 至少一个、`sourceUrl`、`sourceTier`、`evidenceLevel`、`status`。

- `candidate`：允许 `channelId` 为空、日期不全，但仍要有 `sourceUrl`；
- `verified`：必须有 `channelId` 和至少一个日期；来源层级 3 / 证据 C 会告警；
- 同一事件只留一条，合并重复公告时保留最强信源，其余写进 `note`。

## 四、采集流程

1. 从公告 / 名录 diff 发现候选；
2. 打开原始页面，记录 `sourceUrl`、发布日期、发布机关；
3. 判定 `type`（开播 / 停播 / 复播 / 更名 / 改版 / 频率调整 / 合并 / 迁移）；
4. 用台号 / 旧名 / 别名匹配 `channelId`；匹配不到先留空；
5. 写入 `history.json`，标 `candidate`；
6. 二次回源 / 交叉验证后升 `verified`；
7. 跑 `python scripts/validate.py`。

## 五、不收录

- 没有原始 URL 的传闻、搜索结果摘要、缓存页；
- 纯节目调整（节目改版、栏目上下线）不算频道沿革；
- 广告、内容制作、人事任免；
- 只有“可能 / 据说”而没有公告的说法。

## 六、现有线索

> `data/channels/history.json` 是**变更事件的唯一台账**：采集时查到的变更先追加到 `data/channels/candidates/history-candidates.tsv`（12 列），复核后升入 `history.json`；核查到的频率调整 / 更名 / 停播一律先写它，批次采集表只作证据附件。

`data/channels/candidates/guangbomi-changes.tsv` 已有 86 条频道级事件（停播 2 / 更名 5 / 复播 3 / 改版 28 / 开播 45 / 频率调整 3；2011 15 / 2012 39 / 2013 27 / 2023 5），其中 29 条能对上本库台号。全部为层级 3，只作候选；转入 `history.json` 时标 `candidate` / `sourceTier=3` / `evidenceLevel=C`。
