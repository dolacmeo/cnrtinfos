# 2026-12-25 变动说明（广播台标第四、五、六批：6 张）

> 接 batch2-3 之后：18 个 pending 再补 6 张，台标 raw 2,028 → 2,034（广播 763 → 769），无台标 2,513 → 2,507，覆盖率 44.66% → 44.79%。

## 第四批（3 张，官方台站页）

| 台号 | 频道 | 来源 |
|---|---|---|
| 3702121001 | 崂山广播 | https://yunfm.com/fm1902.html 封面 https://img.123tv.cn/file/2023/04/qdls.jpeg（崂山921） |
| 3717001003 | 菏泽音乐广播 | https://yunfm.com/fm360.html 封面 https://img.123tv.cn/file/2023/11-1699883785.jpg |
| 4100001011 | 河南影视广播 | https://www.hndt.com/fm/900/index.html 图 https://www.hndt.com/fm/900/res/dJkNYkGj.jpg（河南广电 FM90.0 MY RADIO） |

## 第五批（1 张，蜻蜓FM）

| 4100001012 | AI潮流音乐台 | https://m.qtfm.cn/channels/15318300 封面 http://pic.qtfm.cn/2020/1111/20201111040035.jpeg（BIG RADIO 936） |

## 第六批（2 张，裁切）

| 台号 | 频道 | 来源 |
|---|---|---|
| 1300001008 | 河北经济广播 | https://www.hebtv.com/2/2gfwz/jjgb/index.shtml 栏目头图 https://www.hebtv.com/public/img/radio/jjgb.jpg（原 1980×410，裁 460×290） |
| 2300001009 | 黑龙江朝语广播 | https://zuiai.tv/radio/HLJFM1035.html 台站图 https://zuiai.tv/static/upload/2025/8/2025080577247009.jpg（原 850×478，裁 350×270） |

## 仍待处理（12 个 → 10 个；后续 batch7 又补 9 个、batch8 补最后 1 个，已清零）

- 5110001002 内江交通广播：已按公告改 `status=closed` 并记 `refs.closedAt=2026-09-28`（见 [changes-20261225-njtgb-close-qdytgb-merge.md](changes-20261225-njtgb-close-qdytgb-merge.md)），不补台标。
- 3700001017 青岛音体广播：已并入 3702001004 青岛音乐体育广播（同频 FM91.5），旧记录删除、名称入别名（见同一链接），不补台标。
- 4300001007 湖南金鹰广播：fanmingming 仅有「金鹰955」吉祥物图，不像台标，未采用。
- 其余 9 个（海城、靖江、平湖、绍兴之声、平潭、宁德、河南信息、成都潮台、新疆柯尔克孜语）：未找到可核实台标，保留 pending，等新源。
