# 网站图标目录

## 目录

- 图标目录：`images/websites/`
- 元信息：`data/websites/websites.json`
- 发布物：`dist/websites.json`（`cnrtinfos/websites/v1`，由 `scripts/build.py` 生成：站点记录原样发布，只补 `generatedAt` 与 `stats`）
- 许可证补充记录：`docs/websites-license.md`
- 图标格式：PNG 或 SVG；文件名 `<site-id>.png` / `<site-id>.svg`；`sites[].logo` 写这个路径（相对仓库根）。

## 字段

| 字段 | 说明 |
|---|---|
| `id` | 稳定 slug，对应 `images/websites/<id>.<ext>` |
| `name` | 网站名称 |
| `domain` | 主域名 |
| `url` | 首页 URL |
| `company` | 所属公司 / 运营主体 |
| `types` | `video` / `audio` / `live` 的组合 |
| `description` | 一句话简介 |
| `logo` | 图标相对仓库根路径 |
| `logoFormat` | `png` / `svg` |
| `logoSource` | 图标下载来源 URL |
| `logoWidth` / `logoHeight` | PNG 实际像素尺寸；SVG 为 null |
| `logoNote` | 可选：图标裁剪或来源说明 |
| `networkLicense` | 可选：该站对应《信息网络传播视听节目许可证》，`{ holder: 目录单位名, list: 目录发布日, no?: 许可证号, issuedAt?: 发证日期, note?: 说明 }`；`no` 只写官网/证书可核实的号码，`issuedAt` 只写有公开证书的日期，未取到号码或未建立对应关系时用 `note` 写明原因 |
| `ownership` | 所有制：`state`（国有 / 国有控股）、`state-invested`（国有参股）、`private`（民营） |
| `ownershipNote` | 可选：股权或控股关系说明 |

## 收录概况

共 88 个站点：在线视频 / 音频 / 直播网站 23 个，按许可证目录补充的运营品牌网站 49 个，以及按 CNPP / Maigoo 榜单补充的 16 个新平台。许可证映射见 `docs/websites-license.md`。

与总局《信息网络传播视听节目许可证》持证机构目录（发布 2025-07-28，403 家）对拍，并逐站点补号：88 个站点均写 `networkLicense`，其中 **66 个带可核实许可证号**，2 个带发证日期（广西广播电视台 `2002007` 2024-07-02、快手 `0123684` 2026-04-14）。其余 22 个在 `note` 里逐条写明核查结果。

补号的关键是**曲线持证**：视听许可证 2016 年后只发给国有独资/国有控股单位，商业平台普遍收购持牌公司。AcFun 的牌照在游艺星际（北京）科技有限公司（`0110563`），西瓜视频的牌照在运城市阳光文化传媒有限公司（`0410466`，即「阳光宽频」），斗鱼在武汉瓯越网视（`1110429`），网易云音乐在广州网易计算机系统（`1908260`）。这四条都是顺着股权关系找到的，只查平台自己的运营主体查不到。

补号取证顺序：官网页脚（须真实浏览器渲染后读文本，纯 HTTP 抓不到 JS 注入的页脚）→ 官网挂出的许可证扫描图（可读号+发证日期）→ 天眼查/爱企查行政许可 → 省局持证名单 → SEC 年报（仅虎牙/斗鱼/荔枝/B站，无号码）。逐条结论见 `docs/websites-license.md`。

所有制分布：国有 / 国有控股 45 个、国有参股 1 个（风行视频）、民营 42 个。

图标优先取 LogosFind / LogoHub / Worldvectorlogo / 维基共享资源的矢量 Logo、官网页眉标与应用商店高清图标；当前 2 个 SVG + 86 个 PNG，PNG 多为 256×256 或 512×512。`logoNote` 记录裁剪或来源说明。图标与商标版权归各网站及公司所有，仅作目录识别与链接展示，权利人提出异议即删除。
