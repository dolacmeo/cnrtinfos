# 第三方内容与协议

本仓库代码 MIT、整理数据 CC BY 4.0（见 [DISCLAIMER.md](../DISCLAIMER.md)）。下列第三方内容**顺延其原协议**，
新增依赖或语料必须在同一提交里补登记。

## 代码依赖（`requirements.txt`）

| 依赖 | 用途 | 协议 |
|---|---|---|
| `jsonschema` | `validate.py` 校验 dist | MIT |
| `pypinyin` | `gen_ids.py` 生成 id slug | MIT |
| `opencc-python-reimplemented` | `name_norm.py` 繁转简（原 `match.py`，随 EPG 移除后迁入） | Apache-2.0 |
| `numpy` / `scipy` | `build_logos.py` 台标 refine（去背景） | BSD-3-Clause |
| `pillow` | `build_logos.py` 图像读写 | MIT-CMU（HPND） |
| `resvg-py` | `build_logos.py` 渲染 raw 里的 SVG（resvg 的 Python 绑定） | MPL-2.0 |

## 语料与数据

| 内容 | 来源 | 协议 | 留痕 |
|---|---|---|---|
| 频道名录 | 广电总局公开名录 | 版权归原发布机关，仅收录整理 | `data/cnnrta/2026-09.json` |
| 候选池（别名 / 台标 / 地方台 / 港澳台 / 机型） | 公开站点与聚合仓库 | 逐源待确认，见 [candidates.md](candidates.md) | `data/**/candidates/*.tsv` |
| 台标来源 | 各播出机构、百科、聚合仓库 | 版权归原权利人 | `channels[].refs.logoSource` |
| Tabler Icons | <https://github.com/tabler/tabler-icons>，提交 `61253b19` | MIT | `images/icons/tabler-icons/`、`manifest.json` |
| 网站图标 | LogosFind、LogoHub、Worldvectorlogo SVG，各网站官网与应用商店高清图标 | 版权归各网站及公司所有，仅作目录识别 | `images/websites/`、`data/websites/websites.json` |
| 设备实物照 | 厂商官网、运营商集采页、论坛拆机帖、电商商品页 | 版权归原权利人 | `images/devices/`、`data/devices/models.json` 的 `images[].sourceUrl` / `pageUrl` |

## 商标与标识

台标、台名、品牌标识、运营商 LOGO 的著作权与商标权归各权利人，本仓库只做收集与格式整理、不主张权利；
来源逐条记在 `channels[].refs.logoSource`、`data/devices/brands.json` 的 `logoSpec`、`data/provider/carriers.json`。
权利人提出异议即按 [DISCLAIMER.md](../DISCLAIMER.md) 第 4 条删除。
