# 港澳台频道官方来源

> 港澳台频道只从官方源起步；社区 IPTV 仓库的 271 条（`data/channels/candidates/hmt-candidates.tsv`）只作对照，不直接入库。

| 地区 | 官方机构 | 入口 | 覆盖 | 备注 |
|---|---|---|---|---|
| 香港 | 通讯事务管理局办公室（OFCA） | [Broadcasting Services Providers](https://www.ofca.gov.hk/en/consumer_focus/operators_information/broadcasting_services_providers/index.html) | 4 家免费电视、付费电视、14 条模拟声音广播频道 | 另有持牌机构 CSV /《A List of Licensed Broadcasting Services in Hong Kong》PDF 可对拍 |
| 澳门 | 邮电局（CTT） | [电信服务监管](https://telecommunications.ctt.gov.mo/IndustrialInfo/License) | 收费电视地面服务、卫星电视广播等牌照 | 频道名用 [TDM 官方“电视、电台及多媒体平台”](https://www.tdm.com.mo/zh-hans/about_us/media_technic) 补充（6 个免费地面电视 + 1 卫星 + 2 FM） |
| 台湾 | 国家通讯传播委员会（NCC） | [频道总表](https://www.ncc.gov.tw/chncc/app/data/list?id=100) / [无线及卫星广播电视事业](https://www.ncc.gov.tw/chncc/app/data/list?id=69) | 无线 / 卫星广播电视事业与频道 | NCC 站点对脚本可能 403，需浏览器或人工取表 |

## 官方源采集结果

| 地区 | 候选表 | TV | 广播 | 来源 | 状态 |
|---|---|---:|---:|---|---|
| 香港 | `data/channels/candidates/hmt-hk.tsv` | 15 | 14 | OFCA 持牌服务表 / 频道资料集 | **已并入** 810000；付费电视 132 条、免费卫星 49 条未收 |
| 澳门 | `data/channels/candidates/hmt-mo.tsv` | 6 | 2 | TDM 官方页（CTT 补持牌机构） | **已并入** 820000；TDM 5 地面 + 1 卫星 + 2 FM；CTT 免费电视持牌表缺 |
| 台湾 | `data/channels/candidates/hmt-tw.tsv` | 20 | 23 | NCC 頻道總表 ODS + 官方廣播台站官網 | **已并入** 710000；广播只收 10 家官方 / 公營（警廣 9 分臺、教育 6 臺，共 23 条），92 家民營 / 社區已移除 |

- 三份表都只收频道 / 电视台 / 媒体集团 / 地区，未收 license / quality / frequencies / aliases；台标已补 80 / 80，缺 0。
- 香港 29 / 澳门 8 / 台湾 43 已按 `group` 名称排序、同组连续编号并入；港澳台名称保留繁体，并补 `nameHans` / `groupHans` 简体字段。
- 香港第 85 台鳳凰衛視香港台按运营方 `鳳凰衛視有限公司` 分组。
- 澳门 `澳門-Macau 96` 按卫星频道计入电视。
- 台标：澳门 8 / 8、香港 26 / 29、台湾 43 / 43；合计 80 / 80，缺 0，来源与缺口见 `data/channels/candidates/hmt-*-logos.tsv` 与 [logo-spec.md](logo-spec.md)。
- 台湾 NCC 主站 JS 被 Cloudflare 403，改走 `api.ncc.gov.tw/chncc/app/data/view?...` 取服务端 HTML、`.../data/doc?...` 下 ODS；电视 20 已补到频道名级。广播只收官方 / 公營 10 家，NCC 92 家民營 / 社區全部移除。详见 `data/channels/candidates/hmt-tw-notes.md`。

## 收录口径

- 只收频道、电视台 / 媒体集团、所属地区；台标可选。
- 台号规则见 [id-spec.md](id-spec.md) §一.4（港澳台）；同一 `group` 连续、按名称排序。
- 官方源优先；社区候选只用于发现缺口，回源后才入库。
