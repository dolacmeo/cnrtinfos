# 2026-12-25 变动说明（第三批：cnstream 台标 / 锚点缺口）

> 本批：补台标 6 张、新增锚点 3 条。范围是 cnstream v0.3.2 **电视播放列表**里没有台标的 10 条；
> 广播播放列表「伴音」组 16 条不在范围内（维护者 2026-12-25 决定）。
> 频道记录 4,492 → 4,495（电视 2,733 → 2,736），台标 1,970 → 1,979。

## 一、来源与决定

- 缺口清单、逐条截图与抓帧记录在 `tmp/cnstream-logogap-20261225/`（`.gitignore` 排除，不入库）；播放地址按仓库红线只留在该目录。
- 维护者决定：① 伴音组不处理；② 黑莓动画名称用 NewTV 前缀（`NewTV黑莓动画`），台标用聚合站透明底版。
- 其余台标按推荐落地：徐州影视文旅、句容生活、茌平综合用聚合站图，CGTN Global Biz、China en Vivo 用 iptv-org 台标库图，河北文旅体育、邢台城市生活、松原生活用流内抓帧裁切。
- 清单名 `NewTV金牌综艺`：2026-12-25 复核更正——`0000000944` 已是正式锚点（IPTV 轮播，有台标）；「X剧场」是腾讯视频剧集厂牌、不是频道。该条在 cnstream 侧只是映射缺失，详见 [changes-20261225-newtv-jpzy-correction.md](changes-20261225-newtv-jpzy-correction.md)。

## 二、补台标（6 张，已有锚点）

| 台号 | 频道 | 台标 | 来源 | `logoCheck` |
|---|---|---|---|---|
| `1300000004` | 河北文旅体育频道 | 流内抓帧裁切 | cnstream 抓帧 `河北文旅体育频道_f2.jpg`，图内「文旅体育」 | 134x63 content 129x60 |
| `1305000002` | 邢台城市生活频道 | 流内抓帧裁切 | cnstream 抓帧 `邢台城市生活频道_f3.jpg`，图内「城市生活」 | 171x81 content 166x75 |
| `2207000002` | 松原生活频道 | 流内抓帧裁切 | cnstream 抓帧 `松原生活频道_f3.jpg`，图内「松原生活」（文字偏淡） | 105x54 content 92x40；内容宽低于 100px 门槛 |
| `3203000003` | 徐州影视文旅频道 | CCSH/IPTV「徐州3.png」 | 图内「徐州·3」，与官网选项卡图标一致 | 270x92 content 262x72 |
| `3211830004` | 句容生活频道 | epg.112114.xyz「句容生活.png」 | 图内「生活频道」；官方台标查无 | 188x156 content 125x132 |
| `3715030002` | 茌平综合频道 | CCSH/IPTV「聊城茌平.png」 | 图内「CPTV」，与同机构 `3715030001` 台标字母标一致；官方查无 | 540x271 content 380x96 |

三个聚合站按名称取不到图的频道（河北文旅体育、邢台城市生活、松原生活）只能用流内裁切。松原生活频道 2026-12-25 重抓 10 分钟（40 帧）仍是「当前直播节目」提示画面，没有更清晰的台标。

## 三、新增锚点（3 条）

| 台号 | id | 名称 | 分类 | 依据 | 台标 |
|---|---|---|---|---|---|
| `0000000087` | `cgtnglobalbiz.cn` | CGTN Global Biz | business | CGTN / CMG 的 FAST 财经频道，2025-11-06 开播 | iptv-org 台标库 688x464 content 610x150 |
| `0000000088` | `chinaenvivo.cn` | China en Vivo | culture | CGTN Español 出品的西语 FAST 频道，2026-11-15 开播 | iptv-org 台标库 256x256 content 238x117 |
| `0000000997` | `newtv-hmdh.cn` | NewTV黑莓动画 | kids | 源清单线索（3 个），与 `0000000967` NewTV黑莓电影同系列 | fanmingming/live 300x180 content 168x170 |

- 台号：中央普通段顺延（`0000000087`、`0000000088`），NewTV 系列续 `0000000997`；id 逐条写进 `data/channels/id-pinned.txt`。
- 别名：`CGTN Global Business`（CGTN 西语稿写法）、`黑莓动画`（台标原文，无 NewTV 前缀），逐条写进 `aliases.curated.tsv`。
- `data/iptv/channels.tsv` 新增 `0000000997` 一行。两条 FAST 频道不在总局名录里，也不属于境内 IPTV 名录，按中央普通频道收录。
- 两条 FAST 频道的 `refs.evidenceBasis` 记「运营方新闻稿 + 源清单」，`refs.operatorSource` / `refs.operatorQuote` 留一手依据；NewTV黑莓动画沿用 NewTV 系列的「仅源清单线索」。

## 四、一手依据

| 频道 | 依据 URL | 原文摘录 | 页面日期 |
|---|---|---|---|
| CGTN Global Biz | https://www.prnewswire.com/news-releases/cctv-cmg-launches-3-specialized-fast-channels-reaching-200-million-global-viewers-302606902.html | 「The newly launched channels -- CGTN Global Biz, China Travel and Discovering China -- will be broadcast 24/7 across 15 major international FAST platforms, reaching nearly 200 million viewers worldwide.」 | 2025-11-06 |
| CGTN Global Biz（别名） | https://espanol.cgtn.com/2025/11/07/ARTI1777315685142788 | 「…sus tres primeros canales internacionales de televisión en streaming gratuitos con publicidad (FAST, por sus siglas en inglés): CGTN Global Business, China Travel y Discovering China.」 | 2025-11-07 |
| China en Vivo | https://espanol.cgtn.com/2026/11/13/ARTI1794479667892544 | 「El próximo 15 de noviembre, CGTN Español estrenará "China en vivo", un nuevo canal en español dedicado a los viajes y la cultura china. El lanzamiento se realizará a través del modelo de televisión FAST.」 | 2026-11-13 |
| 徐州影视文旅频道 | 总局 2026-11 名录快照 `data/cnnrta/2026-11.json`（徐州广播电视台 3310011，节目设置第 3 套「影视文旅」）；徐州广电官网 https://www.huaihai.tv/ 「看电视」选项卡第 3 个图标 | 名录节目名「影视文旅」；官网图标与聚合站图同为「徐州·3」 | 2026-12-25 抓取 |
| 句容生活频道 | 句广网 http://www.jrntv.com/ds/list.shtml 「生活频道」直播入口；总局县级名录 3410048（句容市融媒体中心） | 官网自列「新闻频道 / 生活频道 / 影视频道 / 党建频道」 | 2026-12-25 抓取 |
| 茌平综合频道 | 总局县级名录 3415009（聊城市茌平区融媒体中心） | 机构在册，频道名无官方名录条目 | 2026-12-25 |
| NewTV黑莓动画 | `data/iptv/research/20261225/R1-newtv-heimei.md` | 官方渠道查无频道名录；3 层线索见检索原件 | 2026-12-25 |

台标来源逐条记在 `refs.logoSource` / `refs.logoSourceEvidence`：流内裁切记抓帧文件名与日期，聚合站记 URL 与图内文字，官方查无的写明查无。

## 五、搁置与未处理

- 清单名 `NewTV金牌综艺`：已按 `0000000944` 补 cnstream 映射（见 [changes-20261225-newtv-jpzy-correction.md](changes-20261225-newtv-jpzy-correction.md)）；不建 X剧场锚点。
- 句容生活频道、茌平综合频道的官方台标查无；松原生活频道台标内容宽 92px，待换源。
- 伴音组 16 条不处理。
- 官方台标查无的 5 处既有错配（见 [changes-20261224-iptv-logos.md](changes-20261224-iptv-logos.md) §六）仍搁置。

## 六、校验

- `python scripts/validate.py`：0 error / 70 warning（与本批前一致）。
- `python scripts/gen_ids.py --audit`：4,495 条，人工固定 609 条，clean。
- `gen_aliases.py --check`、`build.py --check`、`build_web.py --check`、`gen_cnnrta.py --check`、`gen_broadcasters.py --check`、`gen_nrta_code.py --check`、`gen_review.py --check`、`check_verified.py`：全部通过。
- `python scripts/build_logos.py verify`：0 error。
- 单元测试 80 项全部通过。

## 七、下游（cnstream）

1. 重导锚点：`python scripts/import_cnrtinfos.py`（或 `--check` 先看差异）。
2. 既有台号一条未变，已映射的流不用改 `tvg-id`。
3. 可新映射 3 条流：黑莓动画 → `newtv-hmdh.cn`、CGTN Global Biz → `cgtnglobalbiz.cn`、China en Vivo → `chinaenvivo.cn`。
4. 6 个补台标的锚点刷新台标索引后，播放列表 `tvg-logo` 即可取到图。

## 八、refine（2026-12-25，维护者要求）

带底色的 4 张由维护者手工 refine：`1300000004` 河北文旅体育、`1305000002` 邢台城市生活、`2207000002` 松原生活、`3211830004` 句容生活。

- 流程：先删这 4 个台号的 x256（PNG + WebP）→ raw 原样复制到 `images/channels/refining/<台号>.png` → 维护者处理 → 成品移入 `images/channels/refine/<台号>.png`。
- 成品与 raw 同画布、RGBA 带透明通道；`build_logos.py verify` 0 error。
- 已按 refine 重建这 4 个台号的 x256 与全部雪碧图，并重建分媒体台标索引与样式表。
- 另：`1201120001` 津南一套（2026-12-24 批次的截图裁切，86×45 不透明底）同法由维护者 refine，成品 `images/channels/refine/1201120001.png`，x256 与雪碧图已重建。
