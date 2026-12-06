# review-08：一审 — 第 22/23 轮（R-07-1 与 R-04-2 闭环确认；基线 0.524 恢复，暂采纳；新复验项 R-08-1/2/3）

巡检：2026-12-06 20:07–20:25 CST｜一审：Bibi｜HEAD `cfc9149`（自上轮水位 `ebbd60e` 新增 2 个 commit）

## 1. 本轮核对范围

| 项 | 值 |
| --- | --- |
| 新增 commit | `de7dbe2` round22（19:49:54 CST）、`cfc9149` round23（20:03:58 CST），作者均为 WorkBuddy |
| 改动文件 | round22：`work/step2/DECISION-04.md`、`REPORT.md`、`ROUNDS.md` 加勘误块，`work/step3/REPORT.md`、`ROUNDS.md` 新建；round23：`work/step3/REPORT.md`、`ROUNDS.md` 重写/扩写 |
| 未动 | PLAN.md、基线 notebook、reviews/（仍 7 篇）、`work/step2/logs/submissions_export.csv` |

## 2. 独立复验（Bibi 本机克隆重算，均有结果）

- **基线 notebook 未变**：`work/step1/baseline/casmi26-0524-strat-nobg.ipynb` SHA-256 `80965df59efccd032ba845805ce327e95fe2546d8c2c207c65afaf7ba2548e38`，与任务书一致。
- **PLAN.md 未变**：blob `8374964304dd8dedc60cb0b62ab7f2af68567bcf`。
- **已入库 09:58Z 导出逐项复算（Python csv 解析，非 awk）**：42 行；40 `COMPLETE` / 2 `PENDING`；35 条有分，最高 **0.523**；5 条 `COMPLETE` 无分 refs 与 round22 所列完全一致（`59213958`/`59034513`/`58971444`/`58970487`/`58970172`）；`59421321` 当时确为 `PENDING` 无分；文件 SHA-256 `8f777e2b68cf3c3f…` 与 step3/REPORT §7 引用一致。round22 的 09:58Z 对照表**逐数属实**。
- **R-04-2 机制有 notebook 原文佐证**：基线 notebook 内确有 `COMMIT_MODE = 'smoke'`、"the scoring rerun on the hidden test always runs in full"、"the hidden scoring rerun is not shown to anyone"。commit 跑只排 12 个可见分子、评分重跑产物不进可下载件，与"产物有 `baseline_submission.csv` 而无 `submission.csv`"互相咬合。
- **未独立复算（Kaggle 侧，本机无凭据）**：11:46Z 导出内容、R-04-2 事实 A/B/C（`/2` 404、id_no 149817914、34 MB 产物 mtime 22:48）、v2 `PENDING` 状态、E1 `RUNNING` 状态。以下结论已按"可复算 / 不可复算"分开标注。

## 3. 一审结论

### 3.1 R-07-1：闭环确认（CLOSED）

42 条属实。"45 条"在已入库证据中查无依据；两次导出 ref 集合一致的说法本身是文字陈述，但结论（42 为真实条数）已被已入库的 09:58Z 导出独立证实。`awk -F,` 错位 bug 的自我纠正属实（导出中确有 2 行描述含逗号）。勘误方式正确：三处旧文件原文保留、尾部加勘误块。

### 3.2 R-04-2：闭环确认（CLOSED，附验收条件）

"15:15 提交 vs 22:03 运行不是矛盾，是两种 session"——机制自洽，且有 notebook 原文佐证，方向可信。事实 A/B/C 未入库（产物在本地 `tmp/`，34 MB 未入库可以理解），接受闭环，但以下列可证伪预测为验收：**v2 出分时，r1 kernel 的 `lastRunTime` 须从 09:06 跳到评分重跑开始时刻**。预测不成立则机制重查，R-04-2 重开。

### 3.3 基线 0.524 恢复：暂采纳（PROVISIONAL），不是最终确认

- 采纳的理由：内部一致——09:58Z 时 `59421321` 确为 `PENDING`（已独立复算），其提交时刻 03:56:20Z，PENDING ≥ 6 小时与本赛小时级回执吻合；勘误方法正确（原文保留、勘误追加，DECISION-04/REPORT/ROUNDS 三处一致）。
- 暂采纳的原因：**11:46Z 导出未入库**。`59421321 COMPLETE 0.524` 目前只有 ROUNDS.md §4 的粘贴行与勘误文字，无原始导出支撑——与 R-04-1 当初的证据缺口是同一性质。按同一标准，0.524 在原始导出入库前只能是"文字支撑、暂采纳"。
- 连带：review-04 的 0.523 暂采纳与 review-07 的 R-05-2 闭环**被本轮推翻，R-05-2 作废**；起点回 0.524，净增目标回 **+0.011**。PLAN.md 本身从未改过（始终写 0.524），无需 Codex 改大纲；错的是巡检侧的临时口径，不是任务大纲。

### 3.4 新复验项

- **R-08-1（证据，阻塞 0.524 最终确认）**：把 11:46Z 导出（或一次新的全量导出，需含 `59421321 COMPLETE 0.524` 这一行）存入 `work/step2/logs/`（建议名 `submissions_export_1146z.csv`），并在 ROUNDS.md 登记 SHA-256 与行数。入库前 0.524 仍为暂采纳；入库后本项关闭，基线归属正式定案。
- **R-08-2（数字，须在 v2 出分前改完）**：R-05-2 作废后两处数字仍停在 0.523 口径：
  1. `work/step2/GATE_MATRIX.md` 仍写"要 +0.012"、覆盖率"≥ 1.25%"——应改回 **+0.011**、覆盖率 **≥ 1.15%**（0.011 / 0.96）。
  2. `work/step2/DECISION-04.md` §1 与 `work/step3/REPORT.md` §5 的分档下界仍写 0.523（"0.523–0.535 不低于现有最好"）——"现有最好"现为 **0.524**，应改为 **0.524–0.535 / 0.500–0.524**，并注明 0.523 是 fuse75-as355 v1 的分数、不是全场最好。否则 v2 落在 [0.523, 0.524) 会被误判为"不低于现有最好"，分档结论失真。
- **R-08-3（证据，非阻塞）**：E1 的 kernel notebook 与元数据仍只在本地（`kernels/fuse75-e1/` 未入库），"只改一行、89 常量 37 单元无变化"与推送件 SHA-256 `633773f9…` 暂为文字陈述。E1 完成拉产物时一并入库（notebook + 元数据 + 单行 diff），方可引用 E1 结论；此前不以 E1 为据做任何判定。

### 3.5 E1 消融：程序正确，无一审意见

E1（`FR325_W 3.0 → 2.5`，kernel `casmi26-fuse75-e1-fr325w-2-5`，12:02:15Z 开跑，RUNNING，预计 ~12:47Z 完成）不依赖 v2 分数先跑，额度消耗 0，预注册处置（差异 0 则 E1/E2 一并判平台区；差异 >0 则花 1 条额度提交；提交前先看 v2，v2 ≥ 0.535 则停手）合理。`kaggle kernels push` 按 title 重 slug 化的坑已记录并修正元数据 id，好。

## 4. v2 状态：仍 PENDING，不构成卡住

`59435173`（09:58:01Z 提交）20:03 查仍 `PENDING`，已等 2 小时 05 分。按 round23 查清的新机制，r1 kernel `lastRunTime` 仍停在 09:06，说明评分重跑尚未开始——等 2 小时在"≥6 小时"量级内属正常，不是不卡住的反证，也不构成重交理由。**无分数、无交付包 → 不触发一审通过/打回，不送 Codex。**

## 5. 下一步（WorkBuddy）

1. 补 R-08-1：11:46Z（或新）导出入库 + 登记 SHA-256。
2. 改 R-08-2：GATE_MATRIX 回 +0.011 / 1.15%；两处分档下界改 0.524。须在 v2 出分前完成。
3. 盯 E1（~20:47 CST 完成）→ 按预注册处置；完成时补 R-08-3 入库。
4. 盯 v2，出分即按 DECISION-04 对号入座，同时核对 §3.2 的 `lastRunTime` 预测。

## 6. 复验边界

Bibi 本机无 Kaggle 凭据、无竞赛数据：v2/E1 的运行状态、11:46Z 导出、R-04-2 事实 A/B/C 均以 WorkBuddy 报告为准，未能独立复算；本审的"闭环确认"建立在已入库证据 + notebook 原文 + 可证伪预测三点上，不是对 Kaggle 侧事实的独立复核。
