# 澳门（820000）候选表缺口与持牌机构说明

> 配套 `hmt-mo.tsv`（8 行：电视 6 + 广播 2）。本文件只记**无频道名可落的持牌机构**与缺口，不新增频道行。
> 采集日 2026-12-03。只做官方源，社区 IPTV（`hmt-candidates.tsv`）未用作入库依据。

## 一、已入库频道（全部来自 TDM 官方页）

`group` = 澳門廣播電視股份有限公司（简称 澳廣視 / TDM；简体作「澳门广播电视股份有限公司」）。
官方页原文（2026-12-03 抓取）：

> 澳廣視下設**五個免費地面數字電視頻道、一個衛星電視頻道及兩個FM電台頻道**，包括《澳視澳門 91台》、《澳視葡文 92台》、《澳門資訊 94台》、《澳門體育 93台》、《澳門綜藝 95台》、《澳門-Macau 96台》衛星電視頻道，以及《澳門電台》及《Rádio Macau》葡文電台頻道…

即「6 个电视」= **5 个免费地面** + **1 个卫星**（澳門-Macau 96），不是 6 个地面频道；8 行与此句逐项对应。

## 二、CTT 持牌机构（有牌照、官方表内无频道名 → 未建行）

| 机构 | 牌照 / 依据 | 官方页 | 处理 |
|---|---|---|---|
| 澳門有線電視股份有限公司 | 收費電視地面服務批給合同（1999 特許，2014 / 2019 / 2024 / 2025-10-08 續期補充合同，BO 第 41 期） | [CTT 收費電視地面服務](https://telecommunications.ctt.gov.mo/Contents/CommonDetails?postUrl=Contents/concession-bb.aspx) | CTT 只给合同摘录，**无频道清单**；付费频道表另表处理，本次不收 |
| 澳門蓮花衛視傳媒有限公司 | 第 1/2008 號准照，卫星电视广播电信服务，2023-12-02 起续期至 2028-12-01（第 176/2023 號行政長官批示） | [CTT 衛星電視廣播系統及服務](https://telecommunications.ctt.gov.mo/Contents/CommonDetails?postUrl=Contents/satbroadcast.aspx) ／ [准照详情](https://telecommunications.ctt.gov.mo/Contents/satbroadcast-n.aspx) | 表内只有持牌人，**无频道名**；官网 `http://www.lotustv.cc/` 抓取失败（socket hang up），不硬造频道名 |
| 絲路衛視控股有限公司 | 第 1/2025 號准照，2025-09-01 第 165/2025 號行政長官批示 | 同上 ／ [准照详情](https://telecommunications.ctt.gov.mo/Contents/satbroadcast-s.aspx) | 同上，**无频道名**；无官网链接 |

三家均为**卫星 / 付费电视**性质，与「免费地面」口径不同；如决定纳入付费 / 卫星持牌频道，需另取各台官网或年报的频道清单，不做推断。

## 三、未解决 / 缺口

1. **CTT 免费电视牌照表缺失**：`/IndustrialInfo/License` 的左侧目录只有「特許／批給合同、公共電信服務、收費電視地面服務、固定公共電信網絡及服務、公共地面流動電信網絡及服務、衛星電視廣播系統及服務、互聯網服務、數據中心服務」八项，**没有免费地面电视 / 声音广播的持牌表**。TDM 的公共广播服务批给合同不在此页，因此「5 地面 + 2 FM 由持牌构成」这一环未能在监管页复核，只有 TDM 自述。
2. **广播频率未取得**：澳门电台 / Rádio Macau 的 FM 频率官方页未列，`frequencies` 留空（按要求本次也不收 frequencies）。
3. **TDM 卫星台是否算「免费卫星电视」**：96 台官网页称「衛星電視頻道」，落地葡语国家；是否计入免费卫星电视范围由维护者定，已按电视 6 条之一列入。
4. **付费频道清单**：澳門有線電視频道表完全未取（不在 CTT 页内），本次不出另表。
5. **台号 / id 未分配**：按要求不做，按 group 排序后统一编号（区划 820000，类型位 0 电视 / 1 广播）。

## 四、来源 URL

- TDM 电视、电台及多媒体平台（繁体，频道名与「五个+一个+两个」原文）：<https://www.tdm.com.mo/zh-hant/about_us/media_technic>
- 同页简体版：<https://www.tdm.com.mo/zh-hans/about_us/media_technic>
- CTT 电信服务监管：<https://telecommunications.ctt.gov.mo/IndustrialInfo/License>
- CTT 收费电视地面服务：<https://telecommunications.ctt.gov.mo/Contents/CommonDetails?postUrl=Contents/concession-bb.aspx>
- CTT 卫星电视广播系统及服务：<https://telecommunications.ctt.gov.mo/Contents/CommonDetails?postUrl=Contents/satbroadcast.aspx>

## 五、未做的改动

未触碰 `channels.json`、`images/`、`docs/`。
