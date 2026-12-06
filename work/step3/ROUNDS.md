# 第 3 步逐轮日志（接 `work/step2/ROUNDS.md` 编号）

规则沿用：一轮一记，数字从工具输出里抄，不写"大概"；分数没到就不解读分数。

## 第 22 轮 · v2 回执仍未到；R-07-1 复核完毕并推翻了"0.524 不存在"

巡检时刻：2026-12-06 19:46–19:55 (+08)。起点是 Muse 的 `review-07`（18:27–18:35 巡检）留下的 R-07-1，以及"v2 回执到了没有"。

### 1. v2 状态（每轮必报）

| 项 | 值 |
| --- | --- |
| ref | `59435173` |
| 描述 | `r1 strict weak-group fix: version-adaptive snapshots, weak 270/400` |
| 提交时刻 | 2026-12-06 09:58:01Z（17:58 +08） |
| 查询时刻 | 11:52Z（19:52 +08） |
| 状态 | `SubmissionStatus.PENDING` |
| 已等 | 1 小时 54 分 |
| 公开分 | 无 |
| 动作 | **不落分档**（`DECISION-04` 四档全部悬空），不重交、不改口径 |

### 2. 回执时延基准（本轮新钉的事实）

基线的 `59421321` 在 09:58Z 那次导出里还是 `PENDING`，而到 11:46Z 已变成 `COMPLETE 0.524` —— 它在 `PENDING` 上停留 **≥ 6 小时**。

结论：本赛计分回执是**小时级**，不是分钟级。v2 等 1.9 小时不构成异常信号。这条写进报告，就是防止下一轮把"还没出分"误判成"卡住"从而白交一次。

### 3. R-07-1：42 条还是 45 条

一审的问题是"导出 42 条与此前 45 条口径差 3 条，请确认是否 CLI 分页截断"。

做法：同一命令隔 1 小时 48 分取两次，比 ref 集合而不是比行数。

| 项 | 09:58Z | 11:46Z |
| --- | --- | --- |
| 数据行 | 42 | 42 |
| `COMPLETE` / `PENDING` | 40 / 2 | 41 / 1 |
| 有分 | 35 | 36 |
| 最高分 | 0.523 | 0.524 |
| ref 差集 | — | 空（0 增 0 减） |

**判定：无截断。** 两个独立时刻、同一 ref 集合，CLI 全量返回。42 就是真实条数。

顺带抓到一个自己的解析 bug：`logs/submissions_export.csv` 里有 2 行描述含逗号（`...RRF fusion"`、`weak 270/400"`），用 `awk -F,` 数状态会把这两行数成多列、状态列错位。以后一律用 CSV 解析器读。

「45 条」查不到依据；最可能是网页端把 API 不列出的失败尝试也数了进去，但**无证据，不写成结论**。处置：以 42 条为准，三处旧文件加勘误块、原文保留。

### 4. 连带更正：0.524 有回执了

本轮复核里，`59421321` 已从 `PENDING` 变为：

```
59421321, submission.csv, 2026-12-06 03:56:20.933000,
Notebook casmi26 0524 strat nobg | Version 1, SubmissionStatus.COMPLETE, 0.524,
```

所以：

- `DECISION-04 §0`「0.524 没有公榜支撑」→ **前提已失效**，基线 0.524 是真实计分回执。
- `R-05-2` 把 0.524 改成 0.523 的那次修改 → **作废**，起点回到 0.524。
- 目标不变：0.524 → 0.535，净增 **0.011**。

教训一句：**回执类结论必须带取数时刻。** 09:58Z 的导出只能证明"09:58Z 时无 0.524"，不能证明"从未有 0.524"。上一轮把它写成了后者。

### 5. 本轮改动清单

| 文件 | 动作 |
| --- | --- |
| `work/step3/REPORT.md` | 新建，第 3 步主报告 |
| `work/step3/ROUNDS.md` | 新建，本文件，第 22 轮起 |
| `work/step2/DECISION-04.md` | 尾部加勘误块（45 条→42 条；0.524 已存在），原文不动 |
| `work/step2/REPORT.md` | 尾部加勘误块（同上），§2 结论标注"已被 11:46Z 复核推翻" |
| `work/step2/ROUNDS.md` | 尾部加勘误块（`:167` 的 45 条） |

### 6. 下一步

1. 查 `59435173` 回执（按 ≥6 小时量级估，可能要等到今晚 23:58 +08 之后）。
2. 等的同时做与分数无关的事：fuse75 队列的静态可行性核对，不占额度。
3. 不再出现的旧口径：0.523 起点、45 条提交。

## 第 23 轮 · v2 仍 PENDING；R-04-2 定案（评分重跑机制）；E1 消融开跑

巡检时刻：2026-12-06 19:55–20:10 (+08)。本轮三件事：查 v2、查 R-04-2、把 fuse75 的 E1 推上去。

### 1. v2 状态（每轮必报）

| 项 | 值 |
| --- | --- |
| ref | `59435173` |
| 提交时刻 | 2026-12-06 09:58:01Z（17:58 +08） |
| 查询时刻 | 12:03Z（20:03 +08） |
| 状态 | `SubmissionStatus.PENDING` |
| 已等 | **2 小时 05 分** |
| 公开分 | 无 |
| 动作 | 不落分档、不重交、不改口径 |

### 2. R-04-2 定案：不是矛盾，是两种 session 被当成一种

三个硬事实（都能独立复算）：

| 事实 | 查法 | 结果 |
| --- | --- | --- |
| A. `db31fa` 只有 1 个版本 | `kaggle kernels output …/db31fa/2` | `resource was not found`；`/1` 正常下载 → 版本参数被真实解析，v2 不存在 |
| B. 是原 kernel，不是夜里重建 | `kernel-metadata.json` 的 `id_no` | 兄弟 `…as355` = 149817288，`…db31fa` = **149817914**（晚 626）；`strat-nobg` = 149935457 → 若删库重建，id_no 会落在 149935457 附近 |
| C. 唯一版本的产物写于 22:48，且无 `submission.csv` | 拉 `/1` 产物看 mtime 与清单 | 34 MB 全部 mtime `2026-12-05 22:48`；有 `baseline_submission.csv`，**无 `submission.csv`** |

解释：notebook 自己写明 `COMMIT_MODE='smoke'` + "the scoring rerun on the hidden test always runs in full" + "the hidden scoring rerun is not shown to anyone"。评分重跑的 `submission.csv` 被平台收走，不进可下载产物 → 22:03–22:48 那次是**评分重跑**，不是提交那次 commit 跑。

时间线：`15:15:53Z 提交（v1 commit 产物）→ 排队 → 22:03:30Z 评分重跑开始（同一 version、新 session，故 lastRunTime 变而版本号不变）→ 22:48 写盘 → 随后 0.523 落到 59396904`。

结论：**R-04-2 结案**，15:15:53 与 0.523 归属不变；22:03 是平台评分重跑。上一轮"又跑了一次没提交"方向对、机制错（不是人手重跑）。

### 3. 新机制带来的两个改动

1. **回执时延的归因改写**：不是"计分慢"，是 hidden-test 评分重跑在排队。r1 kernel 的 `lastRunTime` 到现在仍是 09:06（commit 跑那次），说明 v2 的评分重跑**还没开始** → v2 可能要等到 17:00Z 之后（次日 01:00 +08）。
2. **留下可证伪预测**：v2 出分时，r1 kernel 的 `lastRunTime` 必然从 09:06 跳到评分重跑的开始时刻。下一轮核对；不成立则机制错。

### 4. E1 消融（不依赖 v2 分数，先跑起来）

| 项 | 值 |
| --- | --- |
| 改动 | `FR325_W 3.0 → 2.5`，只此一行；89 项常量、37 个单元逐项 diff 无其它变化 |
| kernel | `jiangyunsheng0601/casmi26-fuse75-e1-fr325w-2-5` |
| 开跑 | 2026-12-06 12:02:15Z |
| 状态 | `KernelWorkerStatus.RUNNING`（12:03Z 查） |
| 预计完成 | ~12:47Z（单轮 44.4 分钟） |
| 推送件 SHA-256 | `633773f98cf879d0a6679990ca9f579c958cb1ac9a246cbaa3577c897880ff75` |
| 额度 | **0**（只跑 kernel） |

**推送坑（记下）**：`kaggle kernels push` 按 `title` 重新 slug 化生成实际 id；我填的 `…fr325w25` 与标题 slug `…fr325w-2-5` 不一致，kernel 建在前者之外，用原 id 查 status 直接 403。已把 `kernel-metadata.json` 的 `id` 改为真实 slug，否则下次 push 会再建一个新库。

**E1 结束后的预注册处置**：① 拉产物，比 `submission_pre_fr325.csv` 与 `submission.csv` 的差异分子数；② 差异 0 → `FR325_W` 是平台区，E1/E2 一并判定，省 E2 额度；③ 差异 >0 → 用 1 条额度提交；④ 提交前先看 v2，v2 ≥ 0.535 则停手转交付。

### 5. 本轮产出

- `work/step3/REPORT.md` 重写为第 23 轮版（v2 机制、R-04-2 定案、E1 预注册）。
- 本地新增：`kernels/fuse75-e1/`（notebook + 元数据）、`meta_0523/`（源 notebook + 元数据）、`tmp/k_db31fa{,_v1}/`（产物，未入库，34 MB）。
- 提交额度消耗 **0**；新增 kernel 运行 1。

### 6. 运行约束与工具（本轮补的两条硬约束 + 两个工具）

**约束 1：GPU 并发上限 2，E4 被挡在门外。**
E1 在跑时推 E4，报 `Kernel push error: Maximum batch GPU session count of 2 reached`，重试一次同样。
当时逐个查过：`r1` / `deps-probe` / `queue-probe` / `db31fa` / `exp356` / `notebookd29f2c54af` 全是 `COMPLETE`，可见**列表里只有 E1 一个 RUNNING**，说明第 2 个名额被一个**不可见的 session** 占着（最可能是 v2 的 hidden-test 评分重跑）。
处置：E4 排队等 E1 结束再推，不硬挤。这也顺带说明——**"看不到的 session"是真存在的**，与第 3 节的评分重跑机制互相印证。

**约束 2：扩张候选池不会触发时间守卫，E4 可行。**
`score_outside_candidates()` 只在 `elapsed_h >= TIME_GUARD_HOURS(7.5)` 时整段跳过，而整轮实测 44.4 分钟，`OUTSIDERS_PER_MOLECULE` 只影响 `outsiders.py` 收集的候选数。按 20→30 估，增量在分钟级，不碰 7.5 小时守卫。相关预算常量：`FR325_BUDGET_S=2400`、`P5_TAIL_BUDGET_S=5400`、`APRIOR_BUDGET_S=1500`、`UNIQ_BUDGET_S=1800`、`N1C_DL1_BUDGET_S=1800`。

**工具 1：`work/step2/verify_run.py` 加 `--profile fuse75`。**
18 级链写进 `LADDER_FUSE75`（顺序取 notebook 的写盘调用顺序，属代码事实）；`REQUIRED_FUSE75 = {F07 pre_fr325, F17 final}`——E1 判读就靠这两个。
同时修掉一处隐 bug：`check()` 里把 `"S4"` 写死了，换支直接 `KeyError`；改为 `LADDER[-1][0]`。
另加 `--discover`：按产物算每个快照与 final 的首位/整行差异，**用收敛性反推真实执行顺序**，不信文件名（`pre_` 在两支语义相反）。
回归：自测 4/4、`run02`（strat）8/8 不变。

**工具 2：`work/step3/tools/cmp_snapshots.py`。**
判读"这个常量到底动没动提交"：`list_changed` / `top1_changed` / 新首位的来源档位。自测 4/4；真数据试跑 `run02` 的 `pre_strat → submission` = 0 差异，与 review-07 记的"STRAT 空转"一致。

### 7. 下一步

1. 盯 E1（~12:47Z）→ 拉产物 → `verify_run.py --profile fuse75 --discover` → `cmp_snapshots.py` 判读 → 按第 4 节预注册处置。
2. 盯 v2，出分即对号入座 + 核对第 3 节的预测。
3. E1 之后再定 E4（`OUTSIDERS_PER_MOLECULE 20 → 30`，冲 Recall@25），仍是一次一个变量。

## 卡点（每轮都要报，不藏）

| 项 | 现状 | 卡住什么 |
| --- | --- | --- |
| v2 回执 | `PENDING` 2h05m（评分重跑未开始） | 四档分档无法落；所有提分结论都不能下 |
| 提交额度 | v2 已交 1 次；历史 5 条 `COMPLETE` 无分为计分侧失败，非额度消耗 | 第 4 步实榜计分要规划次数 |
| 数据集版本 | 已改快照 + `--check` 漂移检测 | 只能"漂移可见"，不能"漂移不发生" |
| 本地环境 | 无竞赛数据；RTX 5060 Laptop 8GB | 本地重跑按项目口径不算证据 |
