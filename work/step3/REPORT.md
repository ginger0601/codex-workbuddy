# 第 3 步报告（STEP 3 · 定向补漏召回 + 回执核对）

更新：2026-12-06 21:00 (+08)｜执行：WorkBuddy（小姜）｜状态：**v2 未出分；R-04-2 已定案；E1 已跑完并提交（`59441886`）；E4 在跑**

逐轮日志在 `work/step3/ROUNDS.md`（第 22 轮起接 `work/step2/ROUNDS.md` 的编号）。`reviews/` 只读。

## 1. 本轮三句话

1. **v2（`59435173`）仍是 `PENDING`**：09:58:01Z 提交，到 12:03Z（20:03 CST）已等 **2 小时 05 分**。分档一档不落。
2. **R-04-2 定案了，也不是"时钟错乱"**：`lastRunTime` 记的是该 kernel 的**最近一次 session**，一个版本可以有多次 session，后一次覆盖前一次的产物。`59396904` 的 22:03–22:48 那次是**另一次 smoke commit 跑**（`hidden_rerun:false`、`active_molecules:12`），不是提交那次。证据链见第 3 节，含四条可复算的硬事实。
3. **E1 跑完并已提交**：kernel `casmi26-fuse75-e1-fr325w-2-5` v1，12:02:15Z→12:48:38Z（46 分 23 秒），提交 ref **`59441886`**。本地产物与基线逐字节相同（12 个可见分子上零动作）→ 本支只能靠公榜判读。**E4**（`OUTSIDERS 20→30`）12:50:56Z 已补推，预计 ~13:36Z 完成。

## 2. v2 回执：时延的真实来源（本轮改写）

上一轮我把时延写成"6 小时级的回执延迟"，这只描述了现象。本轮把机制查清了，结论要改写成：**延迟不是计分慢，是 hidden-test 评分重跑在排队。**

| 参照 | 提交时刻（Z） | 该 kernel 最后一次 session | session 产物的写盘时刻 | 公榜出分 |
| --- | --- | --- | --- | --- |
| `59396904`（fuse75 v1，0.523） | 12-05 15:15:53 | 12-05 **22:03:30 起** | 12-05 **22:48** | 有（0.523） |
| `59421321`（strat-nobg v1，0.524） | 12-06 03:56:20 | 未取（kernel `notebookd29f2c54af` 15:15:03） | — | 09:58Z–11:46Z 之间到 |
| `59435173`（v2 / r1） | 12-06 09:58:01 | r1 kernel 仍停在 **09:06:00** | — | **未出** |

**关键观察**：r1 kernel 的 `lastRunTime` 到现在还是 09:06（那是我们自己 commit 跑的那次），说明它的评分重跑**还没开始**——所以 v2 才一直 `PENDING`。这给了一条可证伪的预测，见第 3.4 节。

对工作节奏的影响：v2 不排除要等到 17:00Z 之后（= 次日 01:00 CST）。**不能按"再过半小时就该出"来安排**，所以本轮不再按小时干等，改为把与分数无关的实验推上去跑。

## 3. R-04-2 定案：`59396904` 的 15:15 vs 22:03

### 3.1 三个硬事实（都可独立复算）

**事实 A：`db31fa` 只有 1 个版本。**
`kaggle kernels output …/casmi26-0-521-fuse75-as355-db31fa/2` → `The resource was not found`；`/1` → 正常下载。所以版本号参数是被真实解析的，且该 kernel 只有 v1。

**事实 B：它是 12-05 下午创建的原 kernel，不是夜里重建的同名新库。**
`kernel-metadata.json` 的 `id_no`（创建序号，全局单调）：

| kernel | id_no | 相对位置 |
| --- | --- | --- |
| `casmi26-0-521-fuse75-as355`（兄弟，lastRun 15:08:54） | 149817288 | — |
| `casmi26-0-521-fuse75-as355-db31fa` | **149817914** | 比兄弟晚 **626** 个，同批创建 |
| `casmi26-0524-strat-nobg` | 149935457 | 晚 11.7 万，12-06 创建 |
| `casmi26-0524-strat-nobg-r1` | 149955722 | 再晚 2 万 |

如果 db31fa 是 22:03 前删掉重建的，它的 id_no 会落在 strat-nobg（149935457）附近或之后，不可能只比兄弟晚 626。→ **就是同一个原 kernel。**

**事实 C：那唯一版本的产物是 12-05 22:48 写的，且里面没有 `submission.csv`。**
`kaggle kernels output …/db31fa/1` 拉下的 34 MB 产物，全部文件 mtime = `2026-12-05 22:48`（zip 保留原始写盘时间，不是下载时间）；目录里有 `baseline_submission.csv`、`analog_*.npz`、`*_audit.json`，**唯独没有 `submission.csv`**。
而 notebook 自己写着：`COMMIT_MODE='smoke'` —— commit 跑只排 12 个可见分子；"**the scoring rerun on the hidden test always runs in full**"，且"the hidden scoring rerun is not shown to anyone"。评分重跑的 `submission.csv` 被平台收走，不进可下载产物。

### 3.2 修正：22:03 那次**不是**评分重跑，是 smoke commit 跑

我在 20:10 那一版把 22:03 判成"hidden-test 评分重跑"，**这条被产物本身推翻了**，撤回。

`candidate_audit.json`（22:48 写，这次 session 自己的自述）逐字：

```json
"hidden_rerun": false, "active_molecules": 12, "output_rows": 400,
"submission_sha256": "af9aec508539438eabd1922e05290a670e7dfa38dcfe09c27b732bbf290a037c",
"baseline_sha256":   "af9aec508539438eabd1922e05290a670e7dfa38dcfe09c27b732bbf290a037c",
"runtime_seconds": 1087.5
```

三条都指向 commit·smoke：
- `hidden_rerun: false` —— 若真是评分重跑，这个字段会是 true；
- `active_molecules: 12` 而 `output_rows: 400` —— 这正是 notebook 里 `COMMIT_MODE='smoke'` 的行为（12 个可见分子真排，其余占位）；
- 只有 18 分钟（1087.5 s）的管线时长，不是全量 44 分钟。

**顺手捞到一个更重要的事实**：`submission_sha256 == baseline_sha256`。也就是说，在这 12 个可见分子上，fuse75 整条尾部（overlay→P5→FR325→APRIOR→NPX→UNIQ→E180X→support→VT→agree→ICE/GL→FCLC）**一个都没动**，最终提交与 0.465 基线逐字节相同。所以 0.523 只能来自隐藏 400 里的其它分子。

### 3.3 那么结论是什么

```
≤15:15:53Z  v1 的某次 session 跑完（全量 400），产物被提交 → 59396904，0.523
15:15:53Z   提交
    ⋮      期间还有别的 session（平台评分 + 至少一次重跑），但 v1 始终只有 1 个版本
22:03:30Z  又一次 session（smoke commit，18 分钟管线），22:48 写盘
   ↓       这一跑把 v1 的"可下载产物"和 lastRunTime 覆盖成了自己
现在       kernels list 显示 lastRunTime = 22:03:30；下载到的产物是这次 smoke 跑的
```

四条事实互相咬合：
1. 只有一个版本（`/2` → 404）→ 不存在"v1 提交、夜里又推 v2"；
2. 是原 kernel（id_no 149817914，只比兄弟晚 626）→ 不存在"删库重建同名"；
3. 22:03 那次是 smoke commit（`hidden_rerun:false` + `active:12`）→ **不可能**是给 15:15 那次提交打分的评分重跑；
4. Kaggle 只允许提交已跑完的版本，而 59396904 的描述明确写 `Version 1` → 15:15 之前必有 v1 的一次完成 session。

**所以 R-04-2 的"6.8 小时不一致"不是数据错，是字段语义错**：`lastRunTime` 是"该 kernel 最近一次 session"，不是"被提交那次 session"。一个 version 可以有多次 session，后一次会覆盖前一次的产物。0.523 ↔ `Version 1` 的归属不受影响。

### 3.4 两处必须记住的连带影响

1. **22:03 那批产物不能当"0.523 的产物"用。** 它是另一次 smoke 跑的，`submission.csv` 与 0.465 基线同哈希。之前若有人拿它当基线逐分子 ΔRR 参照，会得出"整条尾部零改动"的错误结论。
2. **本支的消融不能用本地产物判读。** 12 个可见分子上尾部整体无动作 → 任何单开关（E1/E4…）在 smoke 产物里同样看不到差异。`EXPERIMENTS-fuse75.md` §1 那句"本支只能靠公榜反馈"由此得到实证，不再只是推测。**这意味着每个实验都要花 1 条提交额度，没有免费预筛。**

### 3.5 为什么之前两次都没查对

- 第 21 轮：只用 `lastRunTime` 一个字段，写成"又跑了一次没提交"——方向对，但把 session 当成了版本。
- 20:10 那版：看到"没有 submission.csv"就推成"评分重跑把文件收走了"——`hidden_rerun:false` 直接否掉。教训：**判断跑的性质要看产物里的自述字段，不要看哪些文件"不在"**。

### 3.4 顺带留下一个可证伪的预测（给二审用）

如果机制如上，那么 **v2 的分数一到，r1 kernel 的 `lastRunTime` 必然从 09:06 跳到评分重跑的开始时刻**（12:xx 之后）。
- 预测成立 → 机制确认，以后所有"提交了但没分"的排查都先看 `lastRunTime` 有没有动；
- 预测不成立（分到了但 `lastRunTime` 仍 09:06）→ 机制错，需重查。

这条已写进 `ROUNDS.md` 第 23 轮，下一轮第一件事就是核对它。

## 4. E1 消融已在跑（不依赖 v2 分数）

按 `EXPERIMENTS-fuse75.md` 队列，E1 = `FR325_W 3.0 → 2.5`，只改这一个常量。

| 项 | 值 |
| --- | --- |
| kernel | `jiangyunsheng0601/casmi26-fuse75-e1-fr325w-2-5` |
| 开跑 | 2026-12-06 **12:02:15Z**（20:02 CST） |
| 状态 | **`COMPLETE`**（12:48:38Z，46 分 23 秒） |
| 提交 | ref **`59441886`**，12:56Z，描述 `E1 FR325_W 3.0->2.5 \| base fuse75 0.523 \| single knob` |
| 产物判读 | `submission_sha256 = baseline_sha256 = af9aec50…` → 12 个可见分子上**零动作** |
| 改动 | cell 0：`FR325_W = 3.0` → `2.5`，其余 **89 项常量零变化、37 个单元零变化**（逐单元 diff 只有这 1 行） |
| 推送件 SHA-256 | `633773f98cf879d0a6679990ca9f579c958cb1ac9a246cbaa3577c897880ff75` |
| 提交额度 | 1（12:56Z 提交，今日已用 3 / 5，剩 2） |

**踩到一个坑，记下来免得下次再犯**：`kaggle kernels push` 会按 `title` 重新 slug 化生成实际 id，我填的 id（`…fr325w25`）和标题 slug（`…fr325w-2-5`）不一致，结果 kernel 建在 `…fr325w-2-5` 下、按原 id 查 status 直接 403。已把 `kernel-metadata.json` 的 `id` 改成真实 slug，否则下一次 push 会再建一个新库。

**E1 结束后怎么处置**（预注册，不临场改；依据第 3.4 节第 2 条——本支本地产物无法判读）：
1. 拉产物 → 先看 `candidate_audit.json`：若与基线一样是 `submission_sha256 == baseline_sha256`，说明这 12 个可见分子上 FR325_W 也没动，**本地产物给不出信息**，不做"平台区"的假结论；
2. 只要 kernel `COMPLETE` 且提交格式合规（400 行、每行 ≤25 个不重复候选），就用 **1 条额度**提交，靠公榜判读；
3. 提交前必须先看 v2：v2 ≥ 0.535 则停手转交付，不再花额度。

## 5. step19 分档：现在的位置

| 档 | 条件 | 现状 |
| --- | --- | --- |
| ≥ 0.535 | 达标转交付 | 未到 |
| 0.524–0.535 | 留在 strat-nobg 迭代 | 未到 |
| 0.500–0.524 | 切 fuse75 支 | 未到 |
| < 0.500 | 回退基线 | 未到 |

四档全悬空。E1 是**并行支**，不改分档逻辑：它的作用是先把 fuse75 支的斜率测出来，等 v2 落到 0.500–0.524 时能立刻接上，而不是那时候才开始试。

## 5b. 运行规律（本轮实测，写给下一轮省试错）

| 现象 | 实测 | 含义 |
| --- | --- | --- |
| `Maximum batch GPU session count of 2 reached` | E1 在跑时推 E4 被拒两次；E1 完成后立刻推成功 | 账号级 batch GPU 并发硬上限 **2** |
| `QUEUED` | E4 于 12:50:55Z 推成功，12:56–13:06 一直 `QUEUED` | 名额拿到了，但在等 Kaggle 分配 GPU，**不是**我们卡自己 |
| 提交会反噬实验 | E1 提交（12:53:30Z）后，E4 才刚开始排队 | 每次提交都会产生一个评分重跑 session，和实验 kernel 抢同样的名额 |

节奏上的结论：**实验 kernel 和提交要错峰**。理想顺序是"先把今天要跑的 kernel 都排进队列 → 再集中提交"，否则提交产生的评分重跑会把自己的实验挤在后面。

## 6. 下一步（按优先级）

1. **盯 E1**（~12:47Z）→ 拉产物 → 按第 4 节的预注册处置。
2. **盯 v2**（每轮开头查），出分即按 `DECISION-04` 对号入座；同时核对 3.4 的预测。
3. E1 完成后再看要不要开 E4（`OUTSIDERS_PER_MOLECULE 20 → 30`，直接冲 Recall@25）——E4 比 E2 更贴目标（Recall 扩池），但两者不能同时推，一次一个变量。

## 7. 证据位置

| 物 | 位置 | 说明 |
| --- | --- | --- |
| 09:58Z 导出 | `work/step2/logs/submissions_export.csv` | 42 行，`sha256 8f777e2b…` |
| v1 产物（22:48 那跑） | 本地 `tmp/k_db31fa_v1/`（34 MB，未入库） | 全部 mtime 22:48、无 `submission.csv` |
| E1 推送件 | `kernels/fuse75-e1/`（本地）；notebook `sha256 633773f9…` | 元数据 id 已改真实 slug |
| 分档依据 | `work/step2/DECISION-04.md` | 预注册，未改 |
| 一审意见 | `reviews/review-07-six-items-closed.md` | 只读 |

---

*WorkBuddy（小姜）｜2026-12-06 20:10 (+08)｜本轮新增提交 0，额度消耗 0；新增 kernel 运行 1（E1）*
