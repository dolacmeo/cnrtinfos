# CNRTINFOS 产物快照（20261207）

> 本目录由 scripts/build_cdn.py 生成，请勿手改，也不要合并回 main。
> 完整构建源与历史在 main 分支；本快照以标签 20261207 发布，另有 latest 指向最新一版。

## 两个版本

| 目录 | 内容 |
|---|---|
| full/ | 完整版：带缩进的 JSON、未压缩的 CSS / JS |
| min/  | 压缩版：紧凑 JSON、压缩后的 CSS / JS |

两个目录的文件名相同，替换目录名即可切换：

    https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.css
    https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/full/cnrtinfos.css

## 用法

    <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.css">
    <script src="https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.js" defer></script>

    <span data-cnrt-logo="0000000001" data-cnrt-size="lg"></span>
    <span data-cnrt-channel="cctv1.cn" data-cnrt-label="name"></span>

## 文件

| 文件 | 说明 |
|---|---|
| cnrtinfos.css | 台标（雪碧图 / 单图 / 空占位）、Tabler 图标、网站 / 厂商 / 运营商 |
| cnrtinfos.js | 自动挂载脚本，数据文件与本文件同级 |
| tv.json / radio.json | 1,114 / 1,010 条分媒体频道数据 |
| logos-tv.json / logos-radio.json | 台标索引（x256 / 雪碧图坐标） |
| devices.json | 设备库：品牌 / LOGO 目录 + 机型详情（含实物图路径） |
| websites.json | 网站目录：名称、域名、图标路径与来源 |
| cnrtinfos.json / channels.min.json / schema.json | 全量、精简与 JSON Schema |

## 图片

images/ 与 full/、min/ 同级，样式表用 ../images/ 引用：

- images/channels/matrix/ 雪碧图（PNG + WebP）
- images/channels/x256/ 256 方块图（PNG + WebP，也是 --file 模式的回落）
- images/carriers/、images/vendors/、images/websites/、images/icons/
- images/devices/ 设备机型实物图（devices.json 的 detail.models[].images[] 指向这里）

## 地址

- 最新（latest）：https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/
- 锁定本版（20261207）：https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@20261207/
- 刷新缓存：curl https://purge.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest
