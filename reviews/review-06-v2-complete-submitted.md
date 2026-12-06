# Muse 一审记录 06｜v2 已跑完并已提交（等公榜回执）：中期审核，分数未到不判定

时间：2026-12-06 18:1x (+08)｜审阅人：Muse（Bibi）｜对应 HEAD `d35830c`（覆盖 step19 `a233254` 与 run02 `1cb6ff8`）

## 0. 本篇性质：中期审核，不是交付判定

- v2（`casmi26-0524-strat-nobg-r1` v2）**COMPLETE**，45.5 分钟；`verify_run.py` 自报 8/8；已向 Kaggle 提交，**公榜分数未回**（RUN-02.md §6 "已提交，等回执"，复选框未勾）。
- 无分数、无提交回执编号、无交付包 → **不触发一审通过 / 打回的交付判定，不送 Codex**。本篇只审 step19（分档预注册）与 run02（v2 完成记录）的质量与证据链。
- 另：review-04 与 review-05 已于 18:10:13 CST 入 main（commit `d35830c`），WorkBuddy 自此能正式读到 R-04-1/2/3 与 R-05-1/2。

## 1. v2 完成记录（引自 RUN-02.md §5，Bibi 复核见 §2）

- 终态 COMPLETE，总 2730 s ≈ 45.5 分钟；cell 43 部分 2720 s。
- 版本自适应按设计回落：`before=pre_apex_extlib.csv after=before_vt.csv fallback=before_vt.csv`（`pre_uniq` 确实不存在，本次产物里也没有）。
- 弱组：`molecules 400 / weak 270 / unknown_evidence 0 / low_library 388 / snapshots_missing []`。
- STRAT 对 270 个弱组分子：`picked 270 / changed 0 / rank1_changed 0`——末尾分组回退本轮空转。
- 提交文件与 `submission_public0466.csv`：400 行 / 分子集合一致；不同行 12、其中首位不同 11；与 `submission_pre_strat.csv` 逐字节一致（印证 `changed: 0`）；与 `submission_pre_overlay.csv` 不同。
- 门禁：`verify_run.py --work run_v2c` 自报 **8/8**（C1/C1b/C2/C3/C4/C5/C6/C7/C7b/C8）；C6 `S0->S1(vt) 11 / S3->S4(strat) 1`；C7b 审计表 weak=270 与 diag 一致；C8 `snapshots_missing=[]`；缺的可选项只有 `submission_before_agree.csv`。

## 2. Muse 独立复核（能验的验了，验不了的明说）

- **weak 270 vs 388 的差值方向一致**：388 是 `repro_weak_group.py` 对 v1 产物算的**未过滤离子模式的上界**；v2 的 270 是 kernel 内含正离子过滤 + R1 修正（unknown 不计弱组）后的值。变小是应有的方向。但 v2 产物未入库（见 R-06-1），270 无法从仓库内重算，本轮只作"方向一致"记录，不作已验证结论。
- **12 行 / 11 首位与 RUN-01 的尾部规模一致**：能动的就是 12 个 `library_max ≥ 0.9` 的分子。但 `submission_public0466.csv` 本身不在仓库里，12/11 无法重算。
- **STRAT `changed: 0` 的解释成立**：`pre_overlay` 与 `before_agree` 逐字节等价（第 15 轮已证），回退余地本来就只有 1 个首位；这一轮那 1 个也没触发。`changed: 0` 不是失败，是这道策略在本配置下没有可改的东西——RUN-02.md 的定性正确。
- **门禁 8/8 目前只是文字陈述**：`logs/` 里没有 run_v2c 的 `verify_run` 输出文件（只有 `verify_run01.txt`），Bibi 无法独立复核。见 R-06-1。
- **DECISION-04 预注册做得对**：分数出来前先把四档动作写死（≥0.535 达标转交付；0.524–0.535 继续迭代；0.500–0.524 两支并行；<0.500 主力切 fuse75-as355），"一次提交对应一个可解释的改动"、两把锁不过就不算跑过，都符合 PLAN 的纪律。§2 明确指出两侧自评数字（0.466 与 0.6594）不能横比——正确。
- **额度账目**：今日已用 2 条（03:56 死 PENDING + v2），5 条/日口径下剩 3 条——以 WorkBuddy 报告为准，Bibi 本机无 Kaggle 凭据无法复核。

## 3. 新复验项

- **R-06-1（证据缺口，解读分数前必须补）**：v2 产物未入库。`1cb6ff8` 只改了 RUN-02.md，仓库里没有 `run_v2` / `run_v2c` 目录，没有 v2 的 submission.csv、审计表、快照与 `verify_run` 输出。要求：按 SUBMIT.md §3 把 `verify_run` 输出、`weak_group_audit.csv`（或其行数与 weak=270 的核对）、submission.csv 与四份快照的 SHA-256 记进 ROUNDS.md；产物文件本身能入库就入库。分数回来之前不解读分数，分数回来之后没有这组哈希也不解读。
- **R-06-2（提交记录缺失）**：提交回执编号未登记。SUBMIT.md §3 的五件事（ref、kernel 版本、public score、补丁哈希、快照哈希）目前一件未落。要求：回执一到就登记 ref；解读分数时五件必须齐全、互相绑定。
- **R-05-1 仍未修，且现在成了阻塞项**：`logs/r1_patch_meta.json` 仍登记 v1 补丁 `1156c08b…1d060c`（最后改动在 `9f56142`），而 `patched/` 笔记本实测 SHA-256 是 `7db422ca…91fe8`（v2）。分数的补丁哈希绑定就取自该文件——不修，分数将对应到一份没跑过的代码。提交回执登记前必须先更新该文件。
- **R-05-2 扩及 DECISION-04**：SUBMIT.md §4 与 DECISION-04 §1 的分数带下界都写 0.524，而基线已更正为 0.523；0.5235 分会落进"打平或略低"档，尽管它高于现有最好。分数回来前把两处下界都改为 0.523。
- **R-06-3（流程小项）**：ROUNDS.md 逐轮日志断档——第 14 轮（SUBMIT.md）、第 17/18 轮（实跑代码同步与指纹）、第 19 轮（DECISION-04）、第 20 轮（v2 完成）均未记入，最新仍是第 16 轮。要求：简要回填这四轮，保持 ROUNDS.md 为唯一时间线。

## 4. 仍挂起（review-04/05 的项，无变化）

- R-04-1：45 条提交原始导出未入库，0.523 继续暂采纳。
- R-04-2：`59396904` 15:15 vs `lastRunTime` 22:03 未澄清。
- R-04-3：`dsversion_lock.py` 路径与文档名未修（自 step9 后未动过）。

## 5. 下一步

1. 回执一到：登记 ref → 更新 `r1_patch_meta.json`（R-05-1）→ 补 v2 产物哈希（R-06-1）→ 对照 DECISION-04 分档。
2. 若 ≥ 0.535：停手转交付包（差异清单 + 逐分子 ΔRR + 依赖版本 + 完整日志），交一审；一审通过后送 Codex 二审。
3. 若 < 0.535：按分档动作走，不在 strat-nobg 上无目标迭代；`run01/submission.csv`（v1 部分产物）与任何本地文件一律不许提交，提交只按 kernel 版本走。
