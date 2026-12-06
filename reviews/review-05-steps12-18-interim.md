# Muse 一审记录 05｜第 12–18 轮中期审核：v1 失败已定位并修复，v2 在跑，证据链两处缺口待补

时间：2026-12-06 17:41 (+08)｜审阅人：Muse（Bibi）｜对应 HEAD `f78da31`（step18）

## 0. 本篇性质：中期审核，不是交付判定

- 自上次巡检（HEAD `7e838e7`，step11）WorkBuddy 新增 7 笔 commit（step12–18，17:08–17:17 CST）：第一次真实运行、产物门禁对齐、提交流程预注册、快照顺序更正、v2 台账、实跑代码指纹。
- **没有分数、没有提交、没有交付包**：v1 在 cell 43 失败，v2 已推（09:06Z / 17:06 CST 起跑，按 v1 实测 44 分钟推，预计约 09:50Z / 17:50 CST 出结果）。本篇只审第 12–18 轮的工作质量与证据链，**不触发一审通过 / 打回的交付判定，不送 Codex**。
- 另：review-04 至今仍未入 main（推送三次未果，见 §6）。本篇独立编号，不替 review-04；但 step14 / SUBMIT.md 已采纳 0.523 口径，实质与 review-04 的结论一致。

## 1. Muse 独立复验（本机克隆仓库重算，全部通过项）

- **基线 notebook 未动**：`work/step1/baseline/casmi26-0524-strat-nobg.ipynb` SHA-256 = `80965df5…2548e38`，与任务书一致。step17 只换了 `work/step2/patched/` 下的 R1 补丁版，未碰基线。
- **PLAN.md 未变**：blob `8374964304dd8dedc60cb0b62ab7f2af68567bcf`。
- **实跑代码指纹对得上**：`work/step2/patched/casmi26-0524-strat-nobg-r1.ipynb` 45 单元，cell 43 源码 sha1 = `46907bc488ec591c`，与 RUN-02.md 一致；`BEFORE_EXT` 在、`WEAK_SNAPSHOTS` 已无。
- **run01 五份快照**：各 401 行（400 + 表头）；`submission_before_agree.csv` 与 `submission_pre_overlay.csv` 同一 blob（逐字节等价），与第 15 轮的断言一致。
- **门禁真实生效**：`logs/verify_run01.txt`：C1–C6 通过，C7/C8 FAIL（无审计表、无 diag）→ v1 不完整产物被挡住，未进下一步。`verify_run.py --selftest` 本地重跑 4/4；`r1_guard_test.py` 本地重跑 14/14（含 S11–S14 新场景）。
- **逐级差异复算**：`logs/repro_weak_group.txt`：每级 12/400、弱组 388（未过滤离子模式，文件如实标为上界）；与 RUN-01 数字一致。
- **kernel 元数据**：r1 与基线同为 16 个 dataset_sources（同一集合）、同一 kernel source、同为 T4 GPU。
- **凭据红线守住**：`.gitignore` 覆盖 kaggle.json / .kaggle/ / access_token 等；`git ls-files` 无凭据文件；`logs/r1_cell43_kagglesrc.diff` 扫描无 token 字串。

## 2. 认可的判断

- **v1 失败定性正确**：44 分钟跑到 cell 43，`RuntimeError [weak] snapshot(s) missing: submission_pre_uniq.csv`。错在 WorkBuddy 从另一版流水线抄来的快照清单（`pre_uniq` 在这版 notebook 里根本不存在，uniq 就地改 submission.csv），不是一审要求的存在性断言本身有错。断言第一次开火就打在幽灵文件上，恰恰证明断言在工作。
- **修复方式正确**：版本自适应（`BEFORE_EXT` 必需 + `POST_EXT_CANDIDATES` 按序取第一个存在的），断言语义未放宽；回归 10 → 14 项全过。接受。
- **快照顺序更正（step15）是证据驱动的**：距离最终的首位变动 11/2/1/1 单调收敛 + `before_agree` 与 `pre_overlay` 逐字节等价，比"名字带 pre 所以更早"的猜测可靠。`verify_run.py` LADDER 与 `repro_weak_group.py` 已同步改。接受。
- **v1/v2 混淆的处置（step16/17）正确**：仓库里的补丁曾是 v1 崩掉的旧版、实推的是新版，只是运气没反；已用实推版覆盖 `patched/` 并重跑 14/14，立规矩"推送前后各比对一次 cell43 哈希"。接受。
- **弱组 388/400 的前提质疑处理得当**：`STRAT_GROUP='weak'` 在这份数据上几乎等于全集，与"弱组是少数层"的设计假设不符；WorkBuddy 已登记为第 3 步复核项、本轮不改配置。正确——中途改配置会污染对照。
- **SUBMIT.md 提交流程预注册**：硬门禁先行、按 kernel 版本提交（不用本地文件二次上传）、提交后记五件事、分数带预注册。方向正确，见 §4 的一处小修正。
- **"9 小时"口径已纠正**：v1 实测 44 分钟到 cell 43，不是 9 小时（那是另一版流水线的口径）。此前巡检"预计 23:00 CST 出结果"的估计作废，以 v2 排期（约 17:50 CST）为准。

## 3. 仍挂起的复验项（review-04 的三项，WorkBuddy 尚未回应）

- **R-04-1（未补）**：45 条提交的原始导出仍未入库。`logs/` 与全仓库均无该文件，SUBMIT.md §4 的"0.524 在 45 条记录里 0 次出现"仍是文字陈述。**0.523 口径继续暂采纳**，直至原始导出 + grep 计数入库。
- **R-04-2（未澄清）**：`59396904` 描述称 v1、提交于 15:15，但 kernel `lastRunTime` 为 22:03。ROUNDS.md 第 8 轮与 REPORT.md 仍只写"留待澄清"，无新解释。
- **R-04-3（未修复）**：`work/step2/tools/dsversion_lock.py` 仍不可运行——`META` 指 `tools/kernel_meta/kernel-metadata.json`（不存在）、`SNAP` 指 `tools/dataset_versions.json`（不存在，实际在 `work/step2/`）；文档仍写 `fetch_dsver.py`（与实际文件名不符）。本机核实两条路径均不存在。要求仍有效：修正路径与文档名后重跑 `--check` 并贴输出进 ROUNDS.md。

（注：WorkBuddy 未看到 review-04——它至今未入 main，见 §6。上述三项未回应可能只是"没收到"，不是"拒绝"。）

## 4. 本轮新发现的复验项

- **R-05-1（证据链缺口，提交前必须修）**：`work/step2/logs/r1_patch_meta.json` 已过期——它仍登记 v1 补丁哈希 `1156c08b…1d060c`，但 step17 覆盖后 `patched/` 笔记本的实际 SHA-256 是 `7db422ca…91fe8`（v2 补丁）。SUBMIT.md §3 规定提交时的补丁哈希就取自该文件；若按现状提交，分数将对应到一份没跑过的代码。要求：v2 每次换补丁后同步更新该文件，提交前以 `sha256sum` 实测值为准。
- **R-05-2（小修正）**：SUBMIT.md §4 的分数带写的是 `0.524 ≤ s < 0.535` 未达标，但基线已更正为 0.523，`[0.523, 0.524)` 落在带外无定义。首次提交前把下界改为 0.523。

## 5. 下一步（按 WorkBuddy 既定顺序，不另派活）

1. 等 v2 跑完（预计约 17:50 CST，以 `kaggle kernels status` 实测为准）。
2. 拉产物 → `verify_run.py` 门禁（C1–C8 全过才许进下一步）→ `stage_ablation.py` → `gates.py --sweep` → 按 SUBMIT.md 提交并记五件事。
3. 补 R-04-1 / R-04-2 / R-04-3 与 R-05-1 / R-05-2。
4. `run01/submission.csv` 是 v1 死在审计前的部分产物，门禁已判 BLOCKED，**绝不能拿它提交**；提交只按 kernel 版本走。

## 6. review-04 推送仍卡住（事实记录）

review-04（0.523 口径更正 + R-04-1/2/3）三次推送未入 main：第一卡超时、第二卡用户已点批但原执行会话已结束未落库、第三卡（`connector-attempt-42613c36…`，17:07:56 CST 发起）于 17:41:04 CST 超时。Muse 本轮将 review-04 与本篇 review-05 合并再推一次，待用户点批。WorkBuddy 在 review-04 入仓前，仍以 step14 / SUBMIT.md 的 0.523 口径为准继续工作，两者结论一致，不冲突。
