# 2026-12-24 变动说明（第二批：IPTV 轮播频道台标）

> 本批：新增 71 条境内 IPTV 轮播 / 专有频道、补台标 4 张、规则调整 3 项（台号 / id / 名称）、既有台标错配 5 处搁置。
> 频道记录 4,421 → 4,492（电视 2,733 + 广播 1,759），台标 1,895 → 1,970。

## 一、规则调整（维护者 2026-12-24 决定）

- **台号**：境内 IPTV 名录频道的三位编号 `001`–`999` 全部可用，不分普通 / 800 购物 / 900 付费段；`validate.py` 对带 `refs.iptv` 的记录跳过号段校验，`build_number.py` 增 `--category iptv`。既有台号不动，已腾出的旧号不复用。
- **id**：新频道用「品牌-拼音首字母」，逐条写进 `data/channels/id-pinned.txt` 固定。既有 id 一条未改。
- **名称不含分辨率**：带分辨率的写法进别名；`gen_aliases.py` 对「名称不带、别名带分辨率」的 curated 别名不再按冗余跳过。既有名称未改。

口径见 [decisions.md](decisions.md) §11.1。

## 二、新增（71 条）

| 品牌 | 条数 | 台号 | id 形态 | `refs.iptv.operator` |
|---|---:|---|---|---|
| NewTV | 20 | `0000000977`–`0996` | `newtv-*.cn` | 中国IPTV（央视网·爱上电视传媒） |
| iHOT | 29 | `0000000038`–`0066` | `ihot-*.cn` | 待核 |
| CIBN | 20 | `0000000067`–`0086` | `cibn-*.cn` | CIBN互联网电视（国广东方） |
| 北京 IPTV | 2 | `1100000015`–`0016` | `bjiptv-*.cn` | 北京IPTV |

逐条见 `data/iptv/channels.tsv`（91 → 162 行）。台标全部来自 `atsushi444/iptv`，75 张逐张与上游 raw 文件比对 sha256 一致后原样入 `images/channels/raw/<台号>.png`；`refs.logoSource` 记上游链接，`logoSourceTier=3`。

- 「CIBN HD 纪录片」与「CIBN 纪录片」算一条（`0000000074`），用 HD 台标。
- 「NewTV 魅力潇湘」有两张台标，用上游仓库内的 `NewTV34.png`。
- `0000000046` 的频道名由台标识图读出，入库前建议人工核对原图。

## 三、补台标（4 张）

| 台号 | 频道 | 台标 |
|---|---|---|
| `1100000012` | 北京IPTV大健康频道 | `IPTV/bjdjk.png` |
| `0000000956` | 北京IPTV萌宠TV | `IPTV/bjmctv.png` |
| `0000000968` | 北京IPTV淘剧场 | `IPTV/bjtjc.png` |
| `0000000969` | 北京IPTV淘电影 | `IPTV/bjtdy.png` |

## 四、别名（27 条）

NewTV 18 条、CIBN 9 条：台标原文带 HD 的写法（如 `NewTV HD 动作电影`），来源列记台标 raw 链接。
规则调整的副作用：`3100000909` 新视觉 增别名「新视觉HD频道」（原先按冗余跳过）。

## 五、证据

- 官方渠道查不到这些轮播频道的名录：2026-12-24 逐入口检索运营方官网、官方号、总局与省局公示、运营商官方页、政府采购文件，频道级一手依据 0 条。
- 运营主体查实，逐条留一手依据 `refs.operatorSource` / `refs.operatorQuote`：
  - NewTV 品牌归未来电视有限公司（央视网控股，互联网电视牌照方）；「中国IPTV」由爱上电视传媒（北京）有限公司运营。IPTV 轮播频道用 NewTV 前缀无官方说明。
  - CIBN 由国广东方网络（北京）有限公司运营，是互联网电视（OTT）平台；2016 年总局 IPTV 持证名单里没有；官方称「联播群」。
  - iHOT 品牌归属无一手依据，3 层线索指向华数 / 浙江华数、浙江移动 IPTV。
  - 北京 IPTV 播控系统采购人是北京广播电视台（2026 年政府采购文件）；官方只写「至少 7 个高清自制频道及 1 个 4K 自制频道」，不点名。
- 频道名以台标为准；`refs.sourceListRefs` 列源清单（台标仓库、社区仓库、电视猫 / 恩山清单等）。`evidenceTier`：C 37 条（≥2 个独立源清单）/ D 34 条。

## 六、搁置（5 处台标品牌与记录不符）

维护者决定暂不处理，待另行决定：

| 记录 | 台标 | 问题 |
|---|---|---|
| `3100000921` 古装剧场（SiTV 互动电视） | `NEWTV/NewTV04.png` | 台标是 NewTV 古装剧场 |
| `2300000902` 经典剧场（黑龙江 IPTV，待核） | `CIBN/CIBN01.png` | 台标是 CIBN 经典剧场 |
| `3200000013` 江苏移动4K影视频道 | `other/Jiangsu4.png` | 台标是江苏影视频道 HD |
| `3100000913` 动作影院（SiTV 互动电视） | 与 `0000000077`（CIBN动作影院）字节相同 | 台标是 CIBN 动作影院 |
| `3300000901` 留学世界（付费，已停播） | 与 `0000000081`（CIBN留学世界）字节相同 | 台标是 CIBN 留学世界 |

后两处是本批入库后由 `validate.py` 的内容重复告警发现的。

## 七、校验

- `python scripts/validate.py`：0 error / 70 warning（其中 2 条是上表后两处的内容重复）。
- `python scripts/gen_ids.py --audit`：4,492 条，人工固定 606 条，clean。
- `python scripts/gen_aliases.py --check`、`build.py --check`、`build_web.py --check`、`gen_review.py --check`、`check_verified.py`、`gen_cnnrta.py --month 2026-09 --check`、`gen_broadcasters.py --check`：全部通过。
- 单元测试全部通过。

## 八、下游（cnstream）

1. 重导锚点：`python scripts/import_cnrtinfos.py`（或 `--check` 先看差异）。
2. 既有台号一条未变，已映射的流不用改 `tvg-id`。
3. 71 条新台号可以新映射；`refs.iptv.operator` 为「待核」的 29 条 iHOT 频道请按台标名匹配，不要按运营方匹配。
