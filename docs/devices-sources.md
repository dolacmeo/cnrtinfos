# IPTV 设备品牌来源说明

本文件记录 `data/devices/brands.json` 中全部品牌的来源与证据。名单不是任何单一官方总名录，而是按公开资料整理，并逐品牌标明证据级别；后续新增品牌按同一口径维护。

> 2026-12 起品牌 / LOGO 目录与机型详情随发布物发布为 `dist/devices.json`（顶层 `cnrtinfos/devices/v1`，
> 机型详情内嵌在 `detail` 段，schema `cnrtinfos/devices/models/v1`）；字段与真源一致，只补 `generatedAt`。
> 结构见 [data-model.md](data-model.md)，校验见 `scripts/validate.py`。

## 证据级别

- **A 级**：运营商集团集采 / 中标公示直接点名（最硬证据）。
- **B 级**：运营商定制固件、代工尾缀等可证明为该运营商供货。
- **C 级**：厂商官网、行业报道或电商在售可证明有 IPTV 终端产品（辅助证据）。

当前共 24 个品牌 = 21 个厂商品牌 + 3 个运营商品牌。厂商品牌中 18 家为 A 级，3 家为 C 级（高斯贝尔 IPTV 整机证据偏弱，待核实）。

## 厂商品牌（A 级）

| 品牌 | 依据（年份 / 运营商 / 集采） |
|---|---|
| 华为 huawei | 2017 电信 P30 第 1 名；2016 电信首次集采；2018 联通 4K 集采 14 家 |
| 中兴 zte | 2023 移动固定库；2023 联通；2024 电信 4K 第 1 名 / 8K；2018 联通 4K |
| 创维 skyworth | 2023 移动固定库；2023 联通；2024 电信 4K；2017 电信第 3；2018 联通 4K |
| 烽火 fiberhome | 2023 移动固定库+市场库；2024 电信 4K；2017 电信第 4；2018 联通 4K |
| 天邑 tianyi | 2023 移动市场库；2024 电信 4K/8K；2017 电信第 5 |
| 九联 unionman | 2023 移动固定库；2016 电信；2018 联通 4K；2017 电信递补 |
| 兆能 zhaoneng | 2024 电信 4K/8K；2017 电信第 7；魔百和 M301H-ZN 代工 |
| 海信 hisense | 2023 移动市场库；2023 联通；2017 电信第 6；2018 联通 4K |
| 数码视讯 sumavision | 2023 联通；2024 电信 4K；2018 联通 4K |
| 长虹 changhong | 2024 电信 8K；2017 电信第 8；魔百和 M301H-CH 代工 |
| 九州 jiuzhou | 2023 移动市场库；2016 电信；2018 联通 4K |
| 朝歌 sunniwell | 2024 电信 4K 中标；魔百和 M301H-ZG 代工 |
| 上海诺基亚贝尔 nokia | 2017 电信 P30 递补；2018 联通 4K 14 家（S-010W 系列） |
| UT斯达康 utstarcom | 2018 联通 4K 14 家（MC8638S） |
| 杰赛科技 gci | 2018 联通 4K 14 家（S65）；现名中电科普天科技 |
| 新大陆通信 newland | 2018 联通 4K 14 家（NL-5101） |
| 浪潮 inspur | 2018 联通 4K 14 家（IPBS3930） |
| 友华 youhua | 2024-2025 电信 4K/8K 中标；MT5021 产品页 |

## 厂商品牌（C 级）

| 品牌 | 依据 |
|---|---|
| 同洲 coship | 官网新闻（IPTV / 融合机顶盒）、百度百科产品线 |
| 康佳 konka | 行业报道（IPTV 终端设备提供商；山东 IPTV “融翼”一体机合作方） |
| 高斯贝尔 gosbell | 公司公告 / 年报提及 IPTV 及融合终端布局；IPTV 整机证据偏弱，待核实 |

## 运营商品牌

| 品牌 | 说明 |
|---|---|
| 魔百和 mobaihe | 中国移动智慧家庭机顶盒品牌，2023 年更名“移动高清” |
| 广电慧家 guangdianhuijia | 中国广电智慧家庭品牌 |
| 中国移动终端 cmterminal | 中国移动通信集团终端有限公司，2023 移动集采固定库 / 市场库投标主体，使用中国移动品牌标识 |

## 来源链接

- 2023 中国移动智能机顶盒集采（固定库：创维、中兴、九联、移动终端集团、烽火；市场库另含海信、九州电子、天邑康和）：[新浪科技转载 C114](https://finance.sina.cn/tech/2023-01-05/detail-imxzayip8998933.d.html)
- 2023 中国联通智能机顶盒集采（中兴、海信、创维、数码视讯）：[C114](https://m.c114.com.cn/w119-1244141.html)
- 2024-2025 中国电信 IPTV 智能机顶盒集采（4K 8 家、8K 5 家）：[搜狐/U学在线](https://www.sohu.com/a/793775626_121124362)
- 2017 中国电信 IPTV 智能机顶盒 P30 集采（8 家 + 2 家递补）：[流媒体网](https://v.lmtw.com/mzs/content/detail/id/146124)
- 2016 中国电信 IPTV 智能机顶盒首次集采（8 家）：[讯石光通讯网](http://www.iccsz.com/4g/news.Asp?ID=f7930a2ef791492e91e17b7ae3103d1e)
- 2018 中国联通 IPTV 全 4K 机顶盒集采 14 家及 19 个终端型号（含芯片方案）：[流媒体网](https://lmtw.com/mzw/content/detail/id/163492)
- 魔百盒 M301H/CM201-2 代工尾缀（SM/CW/JL/ZN/ZG/CH）：[ZNDS 固件帖](https://www.znds.com/tv-1240924-1-1.html)
- 同洲 IPTV 产品：[同洲官网新闻](https://www.coship.com/news/121.html)
- 康佳 IPTV 终端：[粤嵌教育转载](https://m.gec-edu.org/scfx/show/5441.html)
- 高斯贝尔运营商 IPTV / 融合终端布局：[高斯贝尔官网](https://www.gospell.com/m/news_view.aspx?fid=t2:4:2&id=724&typefid=4&typeid=4)
- 友华 MT5021 产品页：[友华官网](https://www.youhuatech.com/products/show-17.html)

## 维护约定

- 新增品牌需在 `data/devices/brands.json` 的 `brands[]` 中登记 `code / name / fullName / type / logo / logoSource / website / status`，并填写 `evidenceLevel` 与 `evidenceRefs`（指向 `sources[]`）。
- 品牌 LOGO 统一存 `images/vendors/<code>.png`，真 PNG、宽度 ≥100px；来源记录在 `brands[].logoSource`。
- 型号记录在 `models[]`，至少包含 `brand / model / series / carriers / refs`；能查证芯片方案时填 `cpu`。

---

## 机型详情库（data/devices/models.json）

`data/devices/models.json` 是以**机型**为单位的详细资料库，与 `data/devices/brands.json`（品牌/LOGO 库）分离维护。当前版本：

- **25 个品牌 / 290 个机型**：含华为、中兴、创维、烽火、海信、天邑、九联、兆能、朝歌、数码视讯、长虹、九州、诺基亚贝尔、UT斯达康、杰赛、新大陆、浪潮、友华、同洲、康佳、高斯贝尔、TCL、银河、魔百和、歌华；
- **279 个机型有产品图**（`images/devices/<model-id>.jpg`，来源 URL 与所在页面记录在每条 `images[]`）；
- **258 条来源**（official / procurement / forum / ecommerce / wiki / media），每条机型都带 `refs` 指向 `sources[]`；
- 字段口径：`brand / model / aliases / series / type / carriers / carrierNote / releaseDate / productionPeriod / status / system / hardware / images / notes / evidenceLevel / confidence / dataCompleteness`。

### 证据分级

| 级别 | 定义 |
|---|---|
| A | 运营商集采/中标公告、厂商官方产品页/停售公告等直接证据 |
| B | 官方资料缺失时，由拆机、固件、多个论坛来源互证 |
| C | 单一论坛/电商线索，待进一步核实 |

### 主要来源类别

- **厂商官方**：中兴 ZXV10 B860AV2/B860AV6/B866V2K 产品页与停售公告、烽火 IPTV 机顶盒页、创维数字 E900/E900-S/E820/E909/E951/E920S 产品页、天邑 4K/8K 机顶盒页、九州 PTV-8608/8619/8698EW/9068/92188K 页、朝歌/同洲/高斯贝尔/友华官网等；
- **运营商集采**：2016 电信首次集采、2017 电信 P30、2018 联通全 4K、2023 移动、2023 联通、2024-2025 电信 4K/8K 等；
- **论坛/拆机**：ZNDS、恩山无线论坛、数码之家、CSDN、Bilibili 等公开帖子，用于补充芯片、内存、WiFi、接口、代工尾缀与实物图；
- **电商**：京东、淘宝/天猫、苏宁等商品页，主要用于产品外观与型号标签核对。

### 使用注意

- **生产日期不是统一字段**：同一机型不同批次的生产日期不同，且公开资料通常不披露；本库用 `releaseDate`（发布/上市年份）与 `productionPeriod`（量产/销售周期）描述，具体日期以机身标签为准。
- **图片类型混杂**：`images[]` 中包含整机图、包装图、机身标签图、主板拆机图等不同详细程度的图片，`caption` 会说明；无可靠整机图的机型保持空数组并在 `notes` 注明。
- **多版本机型**：同一型号存在多个芯片/代工版本时，`hardware.cpu` 写“/”分隔的版本，`notes` 说明差异；魔百和 M301H/CM201-2 等以尾缀单独建条目。
- 新增/修订机型：直接编辑 `data/devices/models.json`，确保 `id` 唯一、`refs` 指向已登记 `sources[].id`、图片文件存在于 `images/devices/`。
