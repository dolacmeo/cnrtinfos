# 节目数据与 Web 资源（20261225）

> 本文说明 `dist/` 下**分媒体节目数据**、**频道图（台标）索引**、**样式表**、**页面脚本**的生成物、
> 用法、当前数据规模与覆盖率，以及 jsDelivr 在线调用与版本发布方式。
>
> 数据真源与字段口径见 [data-model.md](data-model.md)、[id-spec.md](id-spec.md)、[logo-spec.md](logo-spec.md)。
> 本目录下所有 `dist/` 文件都是产物：改数据请改 `data/` 与 `web/`，再跑构建脚本。

## 一、产物清单

| 文件 | 内容 | 生成方式 |
|---|---|---|
| `dist/tv.json` | 电视频道数据（2,736 条） | `scripts/build_web.py` |
| `dist/radio.json` | 广播频道数据（1,804 条） | `scripts/build_web.py` |
| `dist/logos-tv.json` | 电视台标索引（文件路径 + 雪碧图坐标） | `scripts/build_web.py` |
| `dist/logos-radio.json` | 广播台标索引 | `scripts/build_web.py` |
| `dist/cnrtinfos.css` | 台标 / 图标 / 网站 / 厂商 / 运营商样式表 | 基础样式 `web/cnrtinfos.base.css` + 数据规则 |
| `dist/cnrtinfos.js` | 自动挂载脚本 | 源文件 `web/cnrtinfos.js` |
| `dist/cnrtinfos.json` | 全量合并数据（原有） | `scripts/build.py` |
| `dist/channels.min.json` | 精简列表（原有） | `scripts/build.py` |
| `dist/schema.json` | JSON Schema（原有；`definitions` 段另含 devices / websites 定义） | `scripts/build.py` |
| `dist/devices.json` | 设备库：品牌 / LOGO 目录 + 机型详情（2026-12 新增） | `scripts/build.py` |
| `dist/websites.json` | 网站目录：名称、域名、图标路径与来源（2026-12 新增） | `scripts/build.py` |

构建顺序固定：

```bash
python scripts/build.py --date 2026-12-25   # 先重建全量 dist
python scripts/build_web.py                 # 再生成分媒体数据与 Web 资源
python scripts/build_web.py --check         # 只比对（CI 同款）
```

## 二、分媒体节目数据

`tv.json` 与 `radio.json` 结构相同，只含一个 `mediaType` 的频道：

```json
{
  "schema": "cnrtinfos/channel-set/v1",
  "mediaType": "tv",
  "generatedAt": "2026-12-25",
  "stats": {
    "channels": 1114,
    "active": 1113,
    "closed": 1,
    "levels": { "central": 76, "city": 682, "county": 4, "province": 352 },
    "categories": { "general": 341, "news": 266, "…": 0 },
    "frequencies": 0,
    "frequencyEntries": 0,
    "logos": 896,
    "logoMissing": 218,
    "logoRate": 80.43,
    "vectorLogos": 6
  },
  "idRule": "台号 = [区划6][类型1][编号3] …",
  "sources": [ { "id": "nrta-2026-11", "title": "广电总局名录快照", "…": "…" } ],
  "channels": [ { "id": "cctv1.cn", "number": "0000000001", "name": "CCTV-1 综合", "…": "…" } ]
}
```

- `channels[]` 的字段与 `dist/cnrtinfos.json` 完全一致，没有新增、没有删减；台标**不写入**频道记录，
  按 [logo-spec.md](logo-spec.md) 的文件命名约定取图，路径统一由台标索引给出。
- `stats` 是本文件内的派生统计；`sources` 与全量产物共用同一份来源登记（当前 15 项）。
- 分媒体文件**不含** `broadcasters`（播出机构）与 `carriers`（运营商）；这两段只在全量
  `dist/cnrtinfos.json` 中发布，避免同一份机构表在两个文件里各存一遍。

### 频道字段

沿用 [data-model.md](data-model.md)：`id` / `number` / `name` / `nameHans` / `group` / `aliases` /
`mediaType` / `category` / `level` / `status` / `region` / `license` / `quality` / `frequencies` /
`languages` / `refs`。港澳台频道保留繁体 `name` / `group`，同时给 `nameHans` / `groupHans`。

## 三、频道图（台标）索引

### 文件组织

台标按**台号**（10 位）命名，不按频道名，频道改名不影响引用：

```
images/channels/raw/<台号>.png        原图（SVG 优先：<台号>.svg）
images/channels/x256/<台号>.png       256×256 透明方块图（另有 .webp）
images/channels/matrix/sprite-<tv|radio>-<首位>.png   雪碧图
images/channels/matrix/index.json     雪碧图坐标索引
```

台号第 7 位是媒体位：`0` = 电视、`1` = 广播。因此电视与广播的台标天然按台号分开，
雪碧图也分别输出 `sprite-tv-*`（9 张）与 `sprite-radio-*`（9 张）。

### 索引结构

`logos-tv.json` / `logos-radio.json`：

```json
{
  "schema": "cnrtinfos/logos/v1",
  "mediaType": "radio",
  "generatedAt": "2026-12-25",
  "stats": { "channels": 1010, "withLogo": 705, "missing": 305, "spriteTiles": 705, "sprites": 9 },
  "sprite": {
    "cell": 256,
    "cols": 16,
    "groups": {
      "radio-0": { "file": "images/channels/matrix/sprite-radio-0.png",
                   "webp": "images/channels/matrix/sprite-radio-0.webp",
                   "cols": 16, "rows": 2, "count": 17 }
    }
  },
  "logos": {
    "0000001001": {
      "id": "cnr-voice.cn",
      "name": "中国之声",
      "raw": "images/channels/raw/0000001001.png",
      "x256": "images/channels/x256/0000001001.png",
      "sprite": { "group": "radio-0", "x": 0, "y": 0, "w": 256, "h": 256 }
    }
  },
  "missing": [ "0000001007", "…" ]
}
```

- `logos` 以**台号**为键；`missing` 列出本媒体无台标的台号，供前端直接渲染占位图。
- `sprite.x/y` 是雪碧图内左上角像素坐标，`w/h` 为格尺寸；`group` 对应 `sprite.groups`。
- 取图优先级：雪碧图（默认）→ `x256` → `raw`；缺失时不生成占位文件，由样式表兜底。

## 四、样式表

### 引入

```html
<link rel="stylesheet" href="dist/cnrtinfos.css">
```

样式表内的资源路径是**相对 `dist/`** 的 `../images/…`，因此必须保持仓库目录结构。
若使用 CDN，见第六节。

### 频道台标

最简写法：一个 `cnrt-logo` + `cnrt-ch-<台号>`：

```html
<i class="cnrt-logo cnrt-ch-0000000001"></i>
<i class="cnrt-logo cnrt-ch-0000001001 cnrt-logo--lg"></i>
```

默认使用**雪碧图**；缺图频道不加类也会自动回落到占位图。可显式选择模式：

| 类 | 用途 |
|---|---|
| `cnrt-logo` | 默认，雪碧图 |
| `cnrt-logo--file` | 单独台标文件（raw，SVG 优先） |
| `cnrt-logo--x256` | 256×256 透明方块图 |
| `cnrt-logo--empty` | 通用空占位 |
| `cnrt-logo--empty-tv` / `cnrt-logo--empty-radio` | 电视 / 广播专用空占位 |

占位图是 **透明背景 + 灰色线条**（内联 SVG，颜色 `#9ca3af`），不请求任何外部图片。
尺寸：

```html
<i class="cnrt-logo cnrt-ch-0000000001 cnrt-logo--xs"></i>  <!-- 1rem -->
<i class="cnrt-logo cnrt-ch-0000000001 cnrt-logo--sm"></i>  <!-- 1.5rem -->
<i class="cnrt-logo cnrt-ch-0000000001"></i>                <!-- 2rem（默认） -->
<i class="cnrt-logo cnrt-ch-0000000001 cnrt-logo--lg"></i>  <!-- 3rem -->
<i class="cnrt-logo cnrt-ch-0000000001 cnrt-logo--xl"></i>  <!-- 4rem -->
```

也可用 CSS 变量在容器上统一改尺寸：

```css
.channel-list { --cnrt-logo-size: 2.5rem; --cnrt-radius: 50%; }
```

雪碧图规则由构建脚本写入变量，无需手算：

```css
.cnrt-ch-0000000001 {
  --cnrt-sprite: url("../images/channels/matrix/sprite-tv-0.png");
  --cnrt-sprite-size: calc(16 * 100%) calc(5 * 100%);
  --cnrt-sprite-pos: 0% 0%;
  --cnrt-file: url("../images/channels/raw/0000000001.png");
  --cnrt-x256: url("../images/channels/x256/0000000001.png");
}
```

### 图标（Tabler Icons）

线性图标走 CSS mask，颜色跟随 `currentColor`：

```html
<i class="cnrt-icon cnrt-i-device-tv"></i>
<i class="cnrt-icon cnrt-i-radio"></i>
<i class="cnrt-icon cnrt-i-player-play"></i>
<i class="cnrt-icon cnrt-i-device-tv-filled"></i>  <!-- 实心版加 -filled -->
<i class="cnrt-icon cnrt-i-device-tv cnrt-icon--lg"></i>
```

可用图标名见 `images/icons/tabler-icons/` 与 [icons.md](icons.md)：线性 86 个、实心 29 个。

### 网站 / 设备商 / 运营商

```html
<span class="cnrt-site cnrt-site-bilibili"></span>
<span class="cnrt-site cnrt-site-cctv"></span>
<span class="cnrt-vendor cnrt-vendor-huawei"></span>
<span class="cnrt-carrier cnrt-carrier-cm"></span>
<span class="cnrt-carrier cnrt-carrier--dark cnrt-carrier-cm"></span>
```

运营商标志原图 1100×300，默认显示 5.5rem × 1.5rem；深色版用 `cnrt-carrier--dark`。
尺寸变量：`--cnrt-site-size`、`--cnrt-vendor-width/height`、`--cnrt-carrier-width/height`。

## 五、页面脚本

### 引入与自动挂载

```html
<link rel="stylesheet" href="dist/cnrtinfos.css">
<script src="dist/cnrtinfos.js" defer></script>

<!-- 台标 -->
<span data-cnrt-logo="0000000001" data-cnrt-size="lg"></span>

<!-- 频道元信息：textContent 会回填名称 -->
<span data-cnrt-channel="cctv1.cn" data-cnrt-label="name"></span>

<!-- 图标 / 网站 / 厂商 / 运营商 -->
<i data-cnrt-icon="device-tv"></i>
<span data-cnrt-site="bilibili"></span>
<span data-cnrt-vendor="huawei"></span>
<span data-cnrt-carrier="cm"></span>
```

- `data-cnrt-channel` 接受**台号**或 **id**；`data-cnrt-label` 支持 `name` / `number` / `id` /
  `category` / `level`，只在元素没有文本时回填。
- 数据按需加载：`tv.json` 与 `radio.json` 各自只请求一次；频道元信息用 `IntersectionObserver`
  延迟到元素进入视口附近，适合长列表。
- 若页面没有引入 `cnrtinfos.css`，脚本会自动插入同目录下的样式表（可用 `autoStyle: false` 关闭）。
- 静态写法 `<i class="cnrt-logo cnrt-ch-0000000001">` 也会被脚本补上 `title` / `aria-label`，
  但仍需样式表才能显示雪碧图。

### JavaScript API

```js
CNRTINFOS.ready(function (api) {
  // 取频道记录
  api.channel("cctv1.cn").then(function (ch) { console.log(ch); });

  // 动态生成台标
  document.body.appendChild(api.logo("0000000001", { size: "lg" }));

  // 动态内容挂载
  api.mount(container);
});
```

配置（须在脚本执行前或通过 API 覆盖）：

```js
CNRTINFOS.configure({
  baseUrl: "/dist/",          // 数据文件所在目录
  files: { tv: "tv.json", radio: "radio.json" },
  lazy: true,
  autoMount: true,
  autoStyle: true,
  metadata: true
});
```

事件：元素加载到频道数据后派发 `cnrt:channel`（`event.detail` 为频道记录），可直接监听：

```js
document.addEventListener("cnrt:channel", function (e) { console.log(e.detail.name); });
```

## 六、jsDelivr 在线调用

产物**只以标签发布**，远端不保留产物分支。每次发布生成一份自包含的静态站点目录（约 149 MB / 约 3,800 个文件），
包含全部成品——数据 JSON、样式表、脚本，以及样式表引用的所有图片，
由日期标签（如 `20261225`）与滚动标签 `latest` 共同引用。

### 1. 两个版本

产物根下并列两个目录，**文件名完全相同**，只换目录名即可切换：

| 目录 | JSON | CSS / JS |
|---|---|---|
| `full/` | 带缩进（可读、便于 diff） | 未压缩（带注释、可调试） |
| `min/` | 紧凑单行 | 压缩版（去注释、折叠空白） |

体积对比（20261207 历史快照；当前工作区体积见 §7.3）：

| 文件 | full | min | 压缩率 |
|---|---:|---:|---:|
| tv.json | 974.5 KB | 644.5 KB | 66% |
| radio.json | 1203.9 KB | 711.3 KB | 59% |
| cnrtinfos.json | 2247.0 KB | 1399.1 KB | 62% |
| logos-tv.json | 253.1 KB | 153.0 KB | 60% |
| logos-radio.json | 202.6 KB | 122.9 KB | 61% |
| devices.json | 597.6 KB | 374.8 KB | 63% |
| websites.json | 74.2 KB | 56.7 KB | 76% |
| cnrtinfos.css | 467.3 KB | 452.2 KB | 97% |
| cnrtinfos.js | 9.8 KB | 6.5 KB | 66% |

CSS 本就逐条规则紧凑，压缩收益有限；JSON 与 JS 收益明显。两版渲染结果逐像素一致（已实测）。
体积按**工作区字节**计（Windows 检出为 CRLF）；仓库内容与 CDN 返回为 LF，数值约小 3–4%，以 Release 附件与 CDN 实际大小为准。

### 2. 三个入口

```
# 最新产物（移动指针，随发布更新）
https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.css
https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/full/cnrtinfos.css

# 滚动标签 latest（同样指向最新产物提交）
https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.css

# 日期标签（不可变，锁定该次发布）
https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@20261225/min/cnrtinfos.css
```

`@latest` 随发布移动，`@20261225` 永远不变。

### 3. 分支目录结构

```
产物根/
├── full/                             完整版
│   ├── cnrtinfos.css / cnrtinfos.js
│   ├── tv.json / radio.json / logos-*.json
│   ├── devices.json / websites.json
│   └── cnrtinfos.json / channels.min.json / schema.json
├── min/                              压缩版（同名文件）
├── images/                           两个版本共用的图片
│   ├── channels/matrix/*.png|.webp   雪碧图（默认模式）
│   ├── channels/matrix/index.json    雪碧图坐标索引（与 Release 包一致）
│   ├── channels/x256/*.png|.webp     256 方块图（--x256，也是 --file 的回落）
│   └── carriers/  vendors/  websites/  icons/  devices/
├── version.json                      版本、统计、两版地址
├── README.md
└── LICENSE / DISCLAIMER.md
```

`full/` 与 `min/` 都在产物根下一层，样式表里的 `../images/…` 正好解析到产物根的 `images/`，
所以**两个版本的样式表内容相同，只有压缩与否的差别**。

雪碧图与 256 方块图**同时提供 PNG 与 WebP**（样式表优先引用 WebP，小约 60%；旧缓存里的 PNG 引用也能命中）。
台标原图 `raw/` 体积过大（159 MB），只随 Release 压缩包与 `main` 分支提供，
分支内 `--file` 模式自动回落到 `x256`。

### 4. 发布流程与提交信息

```bash
python scripts/package_release.py --version 20261225
python scripts/build_cdn.py --version 20261225 --ref main --push
```

`build_cdn.py` 会：

1. 生成自包含产物目录（full/ 与 min/ 两套数据与样式表 + 共用图片）；
2. 用 `scripts/release_notes.py` 生成发布说明，**同时**写进产物提交信息、`RELEASE_NOTES.md` 与 Release 正文——
   三者内容一致，提交信息里写明「本版内容」与「本版变化」；
3. 在产物提交上打 `20261225` 与 `latest` 两个标签并推送。

### 5. 缓存刷新

分支是移动指针，更新后按 jsDelivr 规则刷新：

```bash
curl https://purge.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest
```

标签 `@20261225` 不可变，不需要刷新。

### 4. 最小示例

```html
<link rel="stylesheet"
      href="https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.css">
<script src="https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.js" defer></script>

<span data-cnrt-logo="0000000001" data-cnrt-size="lg"></span>
<span data-cnrt-channel="cctv1.cn" data-cnrt-label="name"></span>
```

> 注意：`fetch` 需要 HTTP(S) 环境，直接双击本地 `file://` 打开会因同源策略读不到 JSON；
> 本地预览请用任意静态服务器（如 `python -m http.server`）。

### 5. 已发布地址（20261225）

| 用途 | 地址 |
|---|---|
| 样式表（最新，压缩版） | <https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.css> |
| 样式表（最新，完整版） | <https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/full/cnrtinfos.css> |
| 页面脚本（最新，压缩版） | <https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/min/cnrtinfos.js> |
| 版本元信息 | <https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@latest/version.json> |
| 锁定版本样式表 | <https://cdn.jsdelivr.net/gh/dolacmeo/cnrtinfos@20261225/min/cnrtinfos.css> |
| Release 页面 | <https://github.com/dolacmeo/cnrtinfos/releases/tag/20261225> |

Release 附件（2026-12-25 包；大小由 `package_release.py` 现算，发布后即为本版附件）：

| 附件 | 大小 | 内容 |
|---|---:|---|
| `cnrtinfos-20261225.zip` | 200.3 MB | 数据、样式表、脚本，以及雪碧图 / 台标 / 网站 / 厂商 / 运营商 / 图标 / 设备照片资源 |
| `cnrtinfos-logos-20261225.zip` | 174.4 MB | README + 台标原图 `images/channels/raw/` 1,970 张 |
| `SHA256SUMS.txt` | 272 B | 两个 zip 与嵌入清单的 sha256，下载后请自行核对 |
| `EMBED-MANIFEST.txt` | 0.4 MB | 最小嵌入清单的逐文件 sha256（4,533 行），`sha256sum -c` 可直接校验 |

校验和以 Release 附带的 `SHA256SUMS.txt` 为准（每次重新打包会变，不在文档里写死）。
`EMBED-MANIFEST.txt` 的哈希按 **Release 包内字节**计算：`dist/cnrtinfos.css`、`dist/cnrtinfos.min.css`、
`dist/logos-tv.json`、`dist/logos-radio.json` 在打包时已把 raw 改写成 x256，对 main / 日期标签直接校验会不一致；
`scripts/validate.py` 不在包里，需从 main 取。

产物快照由脚本生成并推送为标签（full/ 与 min/ 各 11 个文件 + images/ 约 4,520 个文件，合计约 220 MB；只留标签，不留远端分支）。
对 `@latest` 与 `@20261225` 抽样 20 个路径（样式表、脚本、分媒体数据、设备库 / 网站目录、台标 / 图标 / 设备图）：
18 个 200；`images/channels/matrix/index.json` 未随快照发布（404，属预期）；另一个图标文件偶发 403（未命中边缘缓存）。
样式表规则与 20261206 版逐条一致（只改生成日期与新增产物），渲染沿用该版实测结果。

## 七、当前数据规模与覆盖率

数据基准：总局名录截至 **2026-11-30**，产物生成日 **2026-12-25**。权威口径见 [sources.md](sources.md)。

### 7.1 频道

| 指标 | 电视 | 广播 | 合计 |
|---|---:|---:|---:|
| 频道记录 | 2,736 | 1,804 | 4,540 |
| 在播 / 已停播 | 2,726 / 10 | 1,803 / 1 | 4,529 / 11 |
| 中央 / 省 / 市 / 县 | 176 / 646 / 854 / 1,060 | 49 / 470 / 874 / 411 | 225 / 1,116 / 1,728 / 1,471 |
| 港澳台 | — | — | 124（香港 40 / 澳门 12 / 台湾 72） |
| 有别名 | 918 个（1,210 条） | 1,456 个（1,671 条） | 2,374 个（2,881 条） |
| 持证号缺失 | 1,665 | 835 | 2,500 |
| 付费（`license=paid`） | 121 | 2 | 123 |
| 清晰度已证实 | 250（HD 234 / 4K 14 / 8K 2） | 0 | 250 |
| 广播频率 | 0 | 1,348 个 / 3,122 条 | 1,348 个 / 3,122 条 |

电视 13 类（按条数）：综合 1,047、新闻 611、其他 368、付费 159、影视 122、文艺 111、教育 90、
财经 88、体育 35、少儿 35、科教 28、购物 20、农业 18。
广播 14 类：综合 948、交通 279、音乐 151、新闻 135、经济 73、生活 50、文艺 43、农业 31、其他 21、
民族 13、教育 12、老年 8、体育 5、付费 2。

### 7.2 台标 / 频道图

| 指标 | 电视 | 广播 | 合计 |
|---|---:|---:|---:|
| 有台标（raw） | 1,274 | 809 | 2,083 |
| 无台标 | 1,462 | 995 | 2,457 |
| 覆盖率 | **46.56%** | **44.84%** | **45.88%** |
| 其中矢量 SVG | 6 | 5 | 11 |
| x256 方块图（PNG + WebP） | 1,274 | 809 | 2,083 |
| 雪碧图分组 / 格 | 9 / 1,274 | 9 / 809 | 18 / 2,083 |

缺口分布（允许长期空缺，口径见 [decisions.md](decisions.md)）：

- 电视缺 1,462：市级 321、省级 225、县级 907、中央 9；
- 广播缺 1,025：市级 381、省级 220、县级 398、中央 26。

覆盖率分母是**该媒体全部频道**，不是“有公开台标”的频道；缺图不生成占位文件，
由 `cnrt-logo--empty` 的透明底灰线占位图在前端兜底。

### 7.3 其它资源

| 资源 | 规模 |
|---|---|
| 网站目录 | 88 个站点；`images/websites/` 共 106 个图标文件（86 个站点用 PNG、2 个用 SVG，另有同站点多版本副本） |
| 设备库 | 24 个品牌 / 63 个型号（含 LOGO，`dist/devices.json`）；机型详情 25 品牌 / 290 机型 / 279 张实物图 |
| 设备商 LOGO | 24 个品牌 |
| 运营商 LOGO | 4 家（移动 / 电信 / 联通 / 广电），浅色 + 深色共 16 个文件 |
| Tabler 图标 | 线性 86 + 实心 29 = 115 条 CSS 规则 |
| 播出机构 | 411 家（全量 `cnrtinfos.json`） |
| 来源登记 | 15 项（总局快照与原始表） |
| 样式表规则 | 台标 2,083 + 图标 115 + 网站 88 + 厂商 24 + 运营商 4 |

生成物体积（2026-12-25，工作区字节；git / CDN 为 LF 时会略小）：

| 文件 | 大小 |
|---|---:|
| `tv.json` | 2,355.8 KB |
| `radio.json` | 2,003.5 KB |
| `cnrtinfos.json` | 4,427.8 KB |
| `logos-tv.json` | 441.9 KB |
| `logos-radio.json` | 276.0 KB |
| `devices.json` | 597.6 KB |
| `websites.json` | 74.2 KB |
| `cnrtinfos.css` | 588.4 KB |
| `cnrtinfos.js` | 9.8 KB |

### 7.4 覆盖率口径

- **台标覆盖率** = 有 raw 台标（`.png` 或 `.svg`）的频道数 / 该媒体频道总数。
  raw、x256、雪碧图三者当前一一对应（2,083 张），因此三种取图方式的可用率相同。
- **频率覆盖率** = 至少有一条频率的广播频道 / 广播频道总数 = 1,348 / 1,804 = **74.72%**；
  仍无频率 456 个（县级 173 / 省级 192 / 市级 84 / 中央 30）。电视不适用。
- **清晰度覆盖率** = `quality` 非空的电视频道 / 电视频道总数 = 250 / 2,736 = **9.14%**；
  广播无清晰度字段。名录未标注一律为 `null`（未证实），不臆测为标清。
- **持证号覆盖率** = 有 `license` 的频道 / 频道总数 = (4,540 − 2,500) / 4,540 = **44.93%**。
- **别名覆盖率** = 有 `aliases` 的频道 / 频道总数 = 2,374 / 4,540 = **52.29%**。

## 八、构建、发布与 CDN

```bash
# 1. 重建数据与 Web 产物
python scripts/build.py --date 2026-12-25
python scripts/build_web.py

# 2. 校验（CI 同款）
python scripts/build_web.py --check
python scripts/validate.py

# 3. 打包（生成 release 用 zip、SHA256SUMS 与 EMBED-MANIFEST.txt）
python scripts/package_release.py --version 20261225

# 4. 生成产物并推送标签（默认只写 tmp/payload，加 --push 才推远端）
python scripts/build_cdn.py --version 20261225 --ref main
python scripts/build_cdn.py --version 20261225 --ref main --push

# 5. 发布 GitHub Release（需 GITHUB_TOKEN 或 --use-git-credential）
python scripts/publish_github.py --tag 20261225 --assets tmp/release/*.zip \
  tmp/release/SHA256SUMS.txt tmp/release/EMBED-MANIFEST.txt
```

发布约定：

- 版本号 = 发布日期（`YYYYMMDD`，如 `20261225`），同名 git 标签内是**完整**目录（dist + images + web 源）；
- 另有滚动标签 `latest` 指向最新一次发布，供不关心具体版本的引用方使用；
- 产物快照由 `scripts/build_cdn.py` 生成，只以日期标签与 `latest` 引用，不手改、不合并回主干；
- Release 附件为 `cnrtinfos-20261225.zip`（数据、样式表、脚本与图片资源）与
  `cnrtinfos-logos-20261225.zip`（README + 台标原图 `images/channels/raw/`）；另有 `SHA256SUMS.txt`
  与 `EMBED-MANIFEST.txt`（最小嵌入清单的逐文件 sha256，可解压后 `sha256sum -c`）。

## 九、设备库与网站目录（2026-12 新增）

`dist/devices.json` 与 `dist/websites.json` 供嵌入方做「机顶盒品牌选择」与「平台 LOGO」，结构与字段见 [data-model.md](data-model.md)。

| 文件 | 规模 | schema |
|---|---|---|
| `dist/devices.json` | 24 个品牌 / 63 个型号（含 LOGO）+ 机型详情 25 品牌 / 290 机型 / 279 张实物图 | `cnrtinfos/devices/v1`（详情库 `cnrtinfos/devices/models/v1`） |
| `dist/websites.json` | 88 个站点：名称 / 域名 / 图标路径 / 来源 | `cnrtinfos/websites/v1` |

- 路径相对仓库根：`brands[].logo` → `images/vendors/<code>.png`、`sites[].logo` → `images/websites/<id>.<png|svg>`、
  `detail.models[].images[].path` → `images/devices/<model-id>.jpg`；`dist/` 与 `images/` 必须同级；
- 样式表已为每个品牌 / 站点写好取图规则：`.cnrt-vendor-<code>`、`.cnrt-site-<id>`，
  尺寸变量 `--cnrt-vendor-width/height`、`--cnrt-site-size`；
- `cnrtinfos.js` **不加载**这两份 JSON：要按品牌 / 平台渲染列表时，页面自行 `fetch`，图标路径直接从记录里取；
- 两份产物随 `scripts/build.py` 生成，`scripts/validate.py` 校验 schema、引用与图标存在。

```html
<!-- 品牌 LOGO / 平台 LOGO：class + 数据里的 code / id -->
<span class="cnrt-vendor cnrt-vendor-huawei"></span>
<span class="cnrt-site cnrt-site-bilibili"></span>
```

```js
// 品牌选择器：直接读产物，不依赖 JS 库
fetch("/dist/devices.json").then(function (r) { return r.json(); }).then(function (doc) {
  doc.brands.forEach(function (brand) {   // 24 个品牌，logo 是相对仓库根的路径
    console.log(brand.code, brand.name, brand.logo);
  });
});
```

## 十、限制与注意

- 本仓库**不含**任何播放地址、m3u/m3u8、鉴权参数；本样式表与脚本只解决“数据 + 图标”展示。
- 台标、网站图标、厂商与运营商标志的版权归各自权利人，仅用于识别与链接展示（见 [DISCLAIMER.md](../DISCLAIMER.md)）。
- 台标缺口 2,457 个是**已知且允许**的长期状态，不生成假图；新图先进候选池再审核。
- `dist/` 全部是产物；不要手改 `cnrtinfos.css` / `cnrtinfos.js` / 分媒体 JSON / `devices.json` / `websites.json`，改 `web/` 或数据源后重跑脚本。
- 兼容承诺（同 schema 版本只增字段、文件名稳定、日期标签不可变、`dist/` 与 `images/` 同级）见 [decisions.md](decisions.md) §9；
  下游校验用 `python scripts/validate.py`（退出码 0 = 可用）。
- 样式表依赖仓库目录结构（`dist/` 与 `images/` 同级）；单独拿走 `cnrtinfos.css` 而不带 `images/` 时，
  台标会回落到占位图，图标/网站/厂商/运营商也会缺图。
- 浏览器支持：CSS 变量、`mask-image`、`IntersectionObserver` 为现代浏览器基线；
  `fetch` 为必需（旧版 IE 不支持）。
- jsDelivr 对单仓库有 **50 MB 包体上限**，本产物快照约 149 MB：未命中边缘缓存的个别文件可能偶发 403；
  需要全量稳定访问时以 Release 包、GitHub raw 或自托管为准。
