# 协作与提交规矩

> 先规矩、后效率：不合规的改动宁可留在工作区，也不进历史。
> 适用于所有在本仓库动手的人。

## 1. 提交、推送一律先问

- `git commit` / `git push` / `git tag` / 改远程分支 / 改历史（`rebase`、`reset`、`amend`）：**每次都先取得维护者明确同意**，
  说明「哪几个文件、提交消息、推不推」。
- 不提交也可以干活：改文件、跑脚本、建本地分支、`git diff` / `git add -n` / `git stash` 都不需要请示。
- 允许多次来回把改动磨好，但**不要**把半成品提交上去。

## 2. 少提交，按成果归一

- **一次提交 = 一个可验收的成果**，不按文件提交、不按步骤提交。
- 一批相关改动做完、自检通过后再一次性提交。自检至少跑：

```bash
python scripts/build.py --check      # dist 可复现（全量 / 精简 / Schema / devices / websites）
python scripts/build_web.py --check   # 分媒体、台标索引、CSS / JS 可复现
python scripts/gen_frequencies.py --check  # TSV 与 channels.json 一致（只允许已登记漂移）
python scripts/gen_frequency_verify.py --check  # 频率弱来源清单可复现
python scripts/validate.py            # 契约校验 0 ERROR（退出码 0 = 产物可用）
python scripts/check_verified.py      # 已核验文件未被越权改动
python -m unittest discover -s tests -p "test_*.py"   # 单测 + 发布产物 / 文档数字比对
```

- 提交消息按现有风格写清「改了什么 / 依据是什么 / 哪些统计变了」。

## 3. 人工核验 = 锁定

- 核验单：[`data/verified/manifest.tsv`](../data/verified/manifest.tsv)，一行一个文件：
  `path / sha256 / kind / verified_by / verified_at / note`。
- **上了单的文件即锁定**：换源、重新导出、重新抠图都算改动，必须在同一次改动里更新该行的 `sha256`、
  `verified_by`、`verified_at`，并在 `note` 写明重新核验的依据；否则 `scripts/check_verified.py` 直接失败。
- 填单前先拿到人工作出的结论，再用：

```bash
python scripts/check_verified.py --seal images/carriers/cbn.png   # 打印当前 sha256，粘进清单
python scripts/check_verified.py --report                          # 看已锁定了多少、各是什么类型
```

### 3.3 审核台（全类目进度入口）

- 生成：`python scripts/gen_review.py` → `tools/review.html`（外壳）+ `tools/review-data/`（按类目懒加载的数据）。
  页面是单页应用，覆盖 8 个可审核类目 / 13,946 条；总览看领域与类目的完成率，侧栏切换类目，表格分页（50 / 100 / 200）。
- 两种打开方式：
  - **静态**：双击 `tools/review.html`，单文件外壳、按需加载数据、不写回文件；「提交」只生成可复制批次。
  - **直写（推荐）**：双击 `tools/review-server.cmd`（等价 `python scripts/review_server.py --open`），
    标记直接写 `data/review/state.json` 并重建页面；服务只监听 `127.0.0.1:8765`。
- 人工四标签 + 机检（对每个类目通用）：已审核 / 待补充 / 需更换 / 存疑 / 未审核，另列「机检通过（非人工）」；语义与各类目的「什么算核验过」见 [review.md](review.md)。
- 文字修订与候选判定：详情里改字段、选判定，提交记 `state.json` 的 `edits` / `choice`；
  `python scripts/apply_review_edits.py --dry-run` 预览、`--write` 落地（自动跑 build/validate，失败回滚）。
- 页面能力：搜索、仅有缺口 / 已锁定 / 有候选图筛选、全选筛选结果、批量打标、备注、复制已选清单；
  图片类目可看大图，有候选台标的行可并排选图（「用这张」记 `pick`，由 `apply_logo_alternates.py` 落地）。
- 批次：静态模式生成的 `CNRT-REVIEW v2` 文本保存为文件后应用：

  ```bash
  python scripts/apply_review.py batch.txt        # 写 state.json 并重新生成页面
  python scripts/apply_review.py - --dry-run      # 只看会改什么
  ```

  批次带基线哈希，页面过期（state.json 已变）默认拒绝；直写模式同样校验基线并返回 409。
- 与锁定清单的关系：页面的 `data/review/state.json` 记审阅结论；`data/verified/manifest.tsv` 记文件哈希锁。
  文件类标为已审核后，用 `python scripts/check_verified.py --seal <path>` 写哈希，才算真正锁住。
- 维护：改类目只动 `gen_review.py`，改版式只动 `review_template.html`；`python scripts/gen_review.py --check`
  校验 id 与状态键（CI 已接入），详细口径见 [review.md](review.md)。

### 什么算「核验过」

| 类型 | 核验动作 |
|---|---|
| 台标 / 运营商 / 供应商 LOGO | 与官方或权属方页面逐张比对，来源 URL 记进 `refs.logoSource` / `logoSpec` |
| 频道记录 | 对照总局名录或省局公示：台号、名称、层级、区划、类型 |
| 别名 | 对照播出机构官网或省局名录，逐条写依据 |
| 机型参数 | 官网 / 集采公告 / 拆机帖三者其一，证据等级 A/B/C |
| 广播频率 | 台站页面或官方节目表 |

**冲突处理（以总局为最终依据）**：频道身份（名称、机构归属、持证号、级别、频道条数）、
付费 / 教育 / 移动 / 县级名录、发射频率、网络视听持证资格，凡与总局公布数据冲突，**一律以总局为准**；
其它来源只能在总局没有记录的字段上补位。取舍要留痕：写进 `refs`（如 `refs.frequencyUpdatedAt`），
口径层面的取舍写进 [decisions.md](decisions.md)。

## 4. 分支

| 分支 | 用途 | 准入 |
|---|---|---|
| `main` | 日常整理，允许未核验内容 | `build.py --check` + `validate.py` 通过 |
| `release` | 只收已核验内容；`logos.zip` / `cnrtinfos.zip` 从这条分支打 | 追加 `check_verified.py` 通过，核验单与文件一致 |

进 `release` 的方式：核验通过后由维护者把对应提交合进去（`cherry-pick` 或 `merge --ff-only`），
不在该分支上直接改文件。

## 5. 版权与协议

- 仓库代码 MIT、整理数据 CC BY 4.0，原始数据与台标不在授权范围内（见 [DISCLAIMER.md](../DISCLAIMER.md)）。
- 引用的第三方代码/语料顺延其原协议，逐项登记在 [third-party.md](third-party.md)；**新增依赖或语料必须同一次提交补登记**。
- 台标、商标、运营商标识版权归各权利人；本仓库只做收集与格式整理，收到通知即删除。
