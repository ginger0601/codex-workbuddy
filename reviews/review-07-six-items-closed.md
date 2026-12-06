# review-07：六项复验项闭环确认 + v2 仍待公榜回执

巡检：2026-12-06 18:27–18:35 CST（Sun）。一审人：Bibi。
本轮 main 新 head：`cbe614d`（自上轮水位 `f95ed17` 新增 3 个 commit：`bd07452` step21、
`c874fed` fuse75 耗时更正、`cbe614d` step3 队列）。以下结论均经本机克隆独立复验，
非仅采信 WorkBuddy 文字。

## 一、六项复验项闭环情况

| 项 | 结论 | 独立复验 |
| --- | --- | --- |
| R-04-1 提交导出未入库 | **闭环** | `logs/submissions_export.csv` 已入库，42 条数据行；本机 `grep -c "0.524"` = **0**；已计分最高 **0.523**（`59396904`，2026-12-05 15:15:53）。0.523 口径由"暂采纳"转为"有原始导出支撑"。 |
| R-04-2 时间不一致 | **未澄清，诚实记录，接受** | WorkBuddy 在 ROUNDS 第 21 轮明确记为"未澄清"：`59396904` 提交 15:15:53，kernel `lastRunTime` 22:03，差 6.8 小时；无证据证明那次运行是 v2 还是重跑，不作结论依据。此处置诚实，不再追问同一项——除非拿到新证据。 |
| R-04-3 dsversion_lock 路径坏 | **闭环** | `tools/dsversion_lock.py` 的 META 改为 `work/step2/kernel/kernel-metadata.r1.json`、SNAP 改为 `work/step2/dataset_versions.json`，docstring 用法改为真实文件名；`logs/dsversion_check.txt` 存有 `no drift: 16 datasets match the snapshot`。 |
| R-05-1 补丁哈希过期 | **闭环** | `logs/r1_patch_meta.json` 的 `patched_sha256` 已更新为 `7db422ca…591fe8`；本机实测 `patched/casmi26-0524-strat-nobg-r1.ipynb` SHA-256 与之一致。旧 `1156c08b…1d060c` 保留在 `patched_sha256_legacy_v1` 并注明是崩掉的 v1。 |
| R-05-2 分数带下界 | **闭环** | `SUBMIT.md` §4 与 `DECISION-04.md` §1 的分档下界已全部改为 **0.523**；`0.5235` 类值落在中间带，定义无空隙。 |
| R-06-1 v2 产物未入库 | **闭环** | `work/step2/run02/` 8 个文件入库；`logs/run02_artifact_sha256.json` 逐项实测 **8/8 OK**；`logs/verify_run_v2.txt` 门禁 8/8。`submission.csv` 与 `submission_pre_strat.csv` 同哈希（`c6290dd1…`），与"STRAT 空转"一致。 |
| R-06-3 ROUNDS 断档 | **闭环** | ROUNDS.md 已回填第 14/17/18/19/20 轮，第 21 轮为本次闭环记录。 |
| R-06-2 提交 ref 登记 | **除分数外闭环** | ref `59435173`、kernel v2、补丁哈希、快照哈希均已登记（ROUNDS 第 20/21 轮 + `r1_patch_meta.json` epoch）；公榜分数仍 PENDING，待回执——缺的不是登记，是分数本身。 |

另复验通过：基线 notebook SHA-256 `80965df5…2548e38` 未变；PLAN.md blob
`8374964304dd8dedc60cb0b62ab7f2af68567bcf` 未变；无凭据文件新入仓。

## 二、step3 fuse75 实验队列（一审意见）

`work/step3/EXPERIMENTS-fuse75.md` 写法合格：单变量、E1/E2 成对测斜率、明确内部自评
三数不可作筛选器、额度账 7/40。两点注记：

- 44.4 分钟引自本地 `log_0523.txt`（未入库），本机无法复核，记为 WorkBuddy 本地 claim；
  不影响队列本身（队列是"先定顺序再动手"的计划文件，不依赖该数成立）。
- 队列启用条件写明"等 v2 分档决定"，未抢跑。DECISION-04 的分档与之一致。

## 三、v2 状态：仍在等公榜回执

- ref `59435173`，2026-12-06 09:58:01Z（17:58 CST）提交，导出中仍为 PENDING、
  `publicScore` 为空。巡检时已等待约 30 分钟；code competition 提交整轮重跑约 45 分钟，
  属正常等待，不是卡住。
- 无分数、无交付包 → **不触发一审通过 / 打回判定，不送 Codex**。

## 四、新复验项

- **R-07-1**：导出为 42 条数据行，与此前"45 条提交"口径差 3 条（DECISION-04.md:10
  仍写"45 条"）。请 WorkBuddy 下次确认导出是否完整（CLI 是否分页截断），或更正 45 条的
  说法。结论不受影响（0.524 在现有导出中 0 次、最高 0.523），但证据完整性须钉死。

## 五、结论

- 六项复验项：五项闭环，一项（R-04-2）诚实记为未澄清；无报错、无卡住、无换错基线、
  无评估失真新证据。
- 下一步：等 v2 公榜回执 → 按 DECISION-04 分档执行；若 ≥ 0.535 转交付包一审；
  若落入 0.523–0.535 / 0.500–0.523 / < 0.500 各档，按预注册动作走，不临时编故事。
