# 2026-12-25 复核更正：NewTV金牌综艺 / 「X剧场」

## 结论

- **`0000000944` NewTV金牌综艺 早就是正式锚点**（2026-12-24 `8ceb19f` 入库，IPTV 轮播，运营方中国IPTV；`refs.iptv.kind=轮播`）。**不是“cnrtinfos 没有这个锚点”**。
- 该锚点也早有台标：`images/channels/raw/0000000944.png` 来自 atsushi444/iptv `logo/NEWTV/NewTV21.png`（图内「NewTV HD 金牌综艺」），在 `8ff5ac2`（2026-12-23）已入库；x256 与雪碧图正常。
- cnstream 里这一条 `tvg-id` / `tvg-logo` 为空，是**映射缺失**：`state.db` 的 `stream_channel` 没有 `06dd6fdc05108453`，`unmatched` / `name_audit` 仍是 2026-12-16 的旧审计「NewTV金牌综艺品牌频道，锚点无对应项」；锚点 12-24 才入库，之后没有重跑这条的匹配。
- **「X剧场」不是频道，不建锚点**：X剧场是腾讯视频的剧集厂牌（网络剧品牌），不是广电播出机构或 IPTV 轮播频道。2026-12-25 重抓的 4 帧是剧集画面，无「X剧场」字样；12-24 购物广告左上角橙色标也不是可核实的 X剧场 台标。

## 一手线索

- 源 URL `http://ottrrs.hl.chinamobile.com/PLTV/88888888/224/3221225666/index.m3u8` 在 3 份公开源清单里均写作「金牌综艺 / NewTv 金牌综艺 / newtv金牌综艺」（CCSH/IPTV live.txt、hd10180 gist、vircloud cmiptv.txt）。
- 电视猫 `NewTV金牌综艺节目表`：https://www.tvmao.cn/program_satellite/JPZONGYI-w8.html；Nettv `NewTV金牌综艺`：http://www.nettv.live/channel.php?aid=2507；电视眼：「NewTV金牌综艺，是未来电视播出的一档综艺频道」。
- `data/iptv/channels.tsv` 的 0000000944 行：4 个源清单，运营方中国IPTV（央视网·爱上电视传媒），仅源清单线索、无官方名录。

## 已做

- cnrtinfos：补写 `0000000944` 的 `refs.logoSourceEvidence`（atsushi 图与图内文字），raw/x256 原本已存在，台标统计不变（2,044 / 4,540 = 45.02%）。
- cnstream：`state.db` 已写入 `stream_channel(06dd6fdc05108453 → newtv-000000-944.cn, tv)`，备份 `cache/state.db.before-newtv-map-20261225.db`。用 `export_playlists_v030.py` 验证：电视 884 条（带数字ID 884、带台标 884）。
- 未改 cnstream 的已生成 `out/release-v0.3.2/` 成品；重导发布包后这一个条目会正常带上 `tvg-id=0000000944` 和台标 URL。

## 更正前记录

- `docs/changes-20261225-cnstream-logogap.md` 原写「剧集轮播而非频道，不建锚点」「cnstream 侧不动」。该判断作废，原因如上：锚点实际存在，问题是 cnstream 未映射，不是缺锚点。
