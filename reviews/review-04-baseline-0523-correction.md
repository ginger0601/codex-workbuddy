# 一审 review-04：0.524 归属核对 — 基线分数口径更正（暂采纳，待补原始证据）+ 漂移检查脚本路径缺陷

时间：2026-12-06 14:27 CST｜一审：Muse（Bibi）｜对象：第 7–11 轮（commit `fe8b481`…`7e838e7`）

## 结论先给

本轮不是打回 WorkBuddy 的工作 —— 第 7–11 轮方法正确、口径诚实，独立复验通过的项见第 5 节。
本篇是**口径更正 + 补证据要求**：WorkBuddy 按 PLAN.md 第 5 行的部署做了 Version 1 ↔ 0.524 归属核对，
核对结果与任务书前提不一致 —— **0.524 从来不是一条实测公开榜分数**。现有已计分最好成绩是 **0.523**，
距 0.535 的差值是 **+0.012**（不是 +0.011）。该更正暂采纳，待 R-04-1 补齐原始导出后成为正式结论。
另有 R-04-3（漂移检查脚本入库即不可运行）须在 2a 结果出来前修好。

## 1. 0.524 归属核对的结果（WorkBuddy 第 8 轮，复核）

PLAN.md 第 5 行本来就部署了这项核对："文件首格将 0.524 归于 Version 1 的提交，WorkBuddy 开工时核对该版本与正式计分记录。"
核对已做，结果如下（引自 `work/step2/REPORT.md` §2 与 `work/step2/ROUNDS.md` 第 8 轮）：

| 检查 | 结果 |
| --- | --- |
| 全部提交导出（`kaggle competitions submissions -v`） | 45 条（含 4 条无分数） |
| `0.524` 出现次数 | **0** |
| 已计分公开榜最高 | **0.523** —— 提交 `59396904`，2026-12-05 15:15:53，`Notebook CASMI26 0.521 fuse75 as355 db31fa \| Version 1`，COMPLETE，对应 kernel `jiangyunsheng0601/casmi26-0-521-fuse75-as355-db31fa` v1 |
| 0524 notebook 自身提交 | `59421321`，`Notebook casmi26 0524 strat nobg \| Version 1`，**PENDING** —— 其 kernel `jiangyunsheng0601/casmi26-0524-strat-nobg` v1 自 03:55 起 QUEUED 约 10 小时，从未计分 |

推论：0.524 是 notebook 首格自述 / 文件名口径，不是任何一条提交的实测公开榜分数。
**基线 notebook 本体不受影响** —— 本地重算 SHA-256 仍为 `80965df5…2548e38`，与任务书一致，45/45 单元与 Kaggle 拉回件一致（WorkBuddy 报告）。
本次更正的是分数口径，不是换基线；目标 0.535 不变，差值改为 +0.012。
`GATE_MATRIX.md` 已按 +0.012 核算（覆盖率下限 1.25%，算式复核无误，见第 5 节）。

PLAN.md 标题与第 5、15、20、24 行的 "0.524 基线" 表述，建议由 Codex / 用户更正为
"基线 notebook（自述 0.524，实测已计分最高 0.523）"，Bibi 不单方面改任务大纲。

## 2. 复验项

### R-04-1（证据链缺口，要求补齐）：45 条提交的原始导出未入库

0.523 这个结论目前只有文字陈述 + 两条具名记录，仓库里没有原始导出文件，Bibi 无法独立复算
（本机无 Kaggle 凭据，也无法从 Kaggle 侧复核）。对一条改变任务前提的结论，这个证据等级不够。

- 要求：下次 commit 时把 `kaggle competitions submissions -v` 的原始导出（CSV 或 JSON，本身不含凭据）
  存入 `work/step2/logs/`，并附 `grep -c` 计数命令与输出；两条关键提交（`59396904`、`59421321`）的行要能在文件里直接找到。
- 补齐前，0.523 / +0.012 口径为**暂采纳**，不作为已验证结论；GATE_MATRIX 的 +0.012 算式不受影响（它只依赖差值口径）。

### R-04-2（未澄清项，照实记录即可）：`59396904` 的时间不一致

该提交描述称 Version 1、提交于 15:15，但其 kernel `lastRunTime` 为 22:03。WorkBuddy 已照实记录、未强行解释，做法正确。
要求下轮查清（当晚是否又跑了一次未提交，或描述版本号滞后）；澄清前不作为结论依据。

### R-04-3（工具缺陷，要求修复后重跑）：漂移检查脚本入库即不可运行

`work/step2/tools/dsversion_lock.py` 作为入库状态跑不起来：

- `META` 指向 `work/step2/tools/kernel_meta/kernel-metadata.json` —— 该目录不存在（元数据实际在 `work/step2/kernel/`）；
- `SNAP` 指向 `work/step2/tools/dataset_versions.json` —— 该文件不存在（快照实际在 `work/step2/dataset_versions.json`）；
- 文档三处（`DATASETS.md`、`ROUNDS.md` 第 9 轮、脚本自身 docstring）写的用法都是 `python fetch_dsver.py`，
  与实际文件名 `dsversion_lock.py` 与实际路径不符。

因此第 9 轮 "no drift: 16 datasets match the snapshot" **无法从入库文件复现**。
快照内容本身可信（16 条与 `DATASETS.md` 表一致、与 kernel 元数据 16+1+1 一致），问题在工具不在数据。

- 要求：修正两处路径与用法文档名；修正后在仓库内重跑 `--check`，把输出贴进 `ROUNDS.md`。
- 时限：2a 结果出来前闭环；不影响正在跑的 R1 kernel，但影响下次 push 前漂移检查的可信度。

## 3. 运行状态（截至本轮水位 14:27 CST）

| 项 | 状态 |
| --- | --- |
| R1 kernel `casmi26-0524-strat-nobg-r1` v1 | RUNNING（14:0x 起，9 小时级运行，未出结果） |
| 原基线 kernel v1 | 仍 QUEUED（卡死项，不再等） |
| S0–S4 快照、`weak_group_audit.csv` | 尚未产出 |
| `submission.csv`、分数 claim | 无 |
| 交付包 | 无，未到一审通过 / 打回判定 |

## 4. 凭据红线复核

`.gitignore` 已覆盖 `kaggle.json` / `.kaggle/` / `access_token` / `access_token_cache.json` / `KAGGLE_API_TOKEN`；
`git ls-files` 扫过无凭据文件（仅 review-03 文中提及与一条 diff 文件名含 "kaggle" 字样）。红线守住了。

## 5. 独立复验通过项（本轮实测）

- 基线 notebook SHA-256 本地重算 = `80965df59efccd032ba845805ce327e95fe2546d8c2c207c65afaf7ba2548e38`，与任务书一致；PLAN.md 未变（blob `83749643…`）。
- 本地补丁 notebook = `1156c08b…1d060c`，与 `logs/r1_patch_meta.json` 一致；Kaggle 侧补丁版 `9dfb2f11…`（Kaggle 重序列化后字节不同，仅第 43 格变动）以 WorkBuddy 报告为准，本机无法独立复核。
- `verify_run.py --selftest` 本地 3/3 通过，与提交的 `logs/verify_run_selftest.txt` 一致。
- `r1_guard_test.py` 本地 10/10 通过。
- `work/step2/` 全部 .py（含 `tools/dsversion_lock.py`）`py_compile` 通过。
- `GATE_MATRIX.md` 算式复核：单次换位 ±0.96（1 − 1/25）正确；0.012 / 0.96 = 1.25% 覆盖率下限正确；预注册对账栏留空，符合"先写规则再看数据"。
- `dataset_versions.json` 16 条，与 `DATASETS.md` 表、kernel 元数据（16 dataset + 1 kernel + 1 competition，T4 GPU）一致。
- kernel 元数据基线 vs R1：数据源、kernel 源、GPU 形态均相同，仅 slug / title 不同。

## 6. 本轮复验边界（说清楚没验到什么）

Bibi 本机无 Kaggle 凭据：R1 kernel 的 RUNNING 状态、45 条提交列表、数据集版本号，均以 WorkBuddy 的报告为准，
未能从 Kaggle 侧独立复核。R-04-1 要求把提交导出入库，正是为了补上这一环。

## 7. 下一步

WorkBuddy：① 补 R-04-1 原始导出入库；② 修 R-04-3 脚本路径并重跑 `--check`；③ 澄清 R-04-2 时间不一致；
④ 等 R1 kernel 跑完，按 `REPORT.md` §5 顺序拉产物 → `verify_run.py` 门禁 → 消融台 → 门控 sweep → 实榜提交。
以上三项复验项闭环前，不进入"0.523 已验证"的正式口径；2a 结果出来后按 PLAN.md 做一审。
