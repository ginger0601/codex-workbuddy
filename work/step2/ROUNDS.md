# 执行日志（第 2 步起，逐轮回写）

> 本文件代替 issue 留言做主回写通道：GitHub 应用对 issue 写权限返回 `403 Resource not accessible by integration`，
> 但 `contents` 写权限是通的，所以进度一律走 commit + 本文件，账目不清的地方以 commit 为准。

## 第 1 轮 · R1 修复 + 固定候选池消融台

**证据等级：代码静态 + 逻辑回归测试（10/10）。无运行证据，分数栏全部留空。**

R1 的退化链路已复现完整：`rd()` 遇缺失文件返回 `{}` → `pr.get(m,x0)` 与 `cur.get(m,x0)` 同时回落到 `x0` → 两侧恒等 →
「外库未动首位」对每个分子恒真 → 弱组从「低库谱 + 正离子 + 外库未动首位」膨胀为「低库谱 + 正离子」→
第 45 格把整群拉回 `submission_pre_overlay.csv`。

处理方式：**缺失即未知，未知不计入弱组**，同时逐分子落审计表；严格档见第 6 轮。

| 点 | 改前 | 改后 |
| --- | --- | --- |
| 快照缺失 / 分子不在表内 | 判等 → 进弱组 | 记 `unknown`，不进弱组 |
| 审计 | 无 | `weak_group_audit.csv` + `weak_group_diag.json` |
| 异常 | 无 | 见第 6 轮：提交运行断言失败、rerun 降级 |

第 6 轮按一审意见补了存在性断言：提交运行（非 rerun）缺快照直接抛，rerun 才允许降级。
两档并存的理由：断言防"带着错分组出 submission"，降级防"9 小时成果连带作废"，两条诉求不冲突。

回归测试（`r1_guard_test.py`，纯 stdlib）：

| 场景 | 基线判定 | 补丁判定 | 结论 |
| --- | --- | --- | --- |
| S3 快照文件缺失 | 3 个全误判为弱组 | 0 弱组 / 3 unknown | 已纠正 |
| S4 分子不在快照内 | 多判 1 个 | 纠正 | 已纠正 |
| S1 / S2 / S5 / S6 | 与补丁一致 | 一致 | 无回归 |
| S7–S10 严格档 | 无此机制 | 提交抛、rerun 降级、手动关、齐全不抛 | 符合预期 |

补丁只动第 43 格：`80965df5…2548e38` → `1156c08b…1d060c`；签名向后兼容，第 45 格无需改。

消融梯子（固定候选池，纯排序）：

| 阶段 | 文件 | 开关 |
| --- | --- | --- |
| S0 | `submission_pre_overlay.csv` | — |
| S1 | `submission_pre_an2.csv` | overlay = S1−S0 |
| S2 | `submission_pre_icegl2.csv` | an2 = S2−S1 |
| S3 | `submission_pre_strat.csv` | icegl = S3−S2 |
| S4 | `submission.csv` | strat = S4−S3 |

指标口径：弱组/非弱组分别出 Top-1、Recall@25、MRR@25；每开关记换对/换错/首位变动/净 ΔRR；
分母只算被真值覆盖的分子；无真值时不填 MRR，只出结构统计。

## 第 2 轮 · 首位门控

`gates.py`：G0 无可换候选 / 首位无法映射 → G1 库谱盾（`lead_lib ≥ 0.90`）→ G2 库谱已命中（`lib_max ≥ 0.825`）
→ G3 库谱分差（`cand_lib ≥ lead_lib + gap_min`）→ G4 加合物一致性。每次决定记原因，`--sweep` 枚举盾/分差两档。

字段策略：必需列 `molecule_id / library_max / main_rank / metric_key` 缺一即失败；可选列（`adduct`、诊断碎片）靠列名探测，
探不到就标 `skipped`。启动第一行打印真实 schema，**不猜列名** —— 猜错的代价是跑完 9 小时才发现整条门控走空特征。

## 第 3 轮 · 开发集 / 留出集划分

`split_dev_holdout.py`：结构键（InChIKey14，无 RDKit 退化规范化 SMILES）整块哈希，同一结构不跨集。
自测：600 组、留出占比 0.316、跨集泄漏 0、同 seed 可复现（`logs/split_selftest.txt`）。二审必查的泄漏项。

## 第 4 轮 · 排序模型骨架

`pairwise_ranker.py`：吃 `gates.py` 落下的 `features.csv`（契约：`molecule_id / lead_key / cand_key / lead_lib /
cand_lib / lib_max / in_list`），三组对照 RULE / LOGIT / LGBM LambdaRank，缺库则标 `skipped` 不静默降级。

口径分开写：换对换错与 `net_hits` 在这张 pair 表上算；ΔRR 必须有完整候选列表，由 `stage_ablation.py` 出。
两处不共用"MRR"这个栏名，避免拿 ±1 的粗算冒充分数。

## 第 5 轮 · 消融台验真（本轮唯一带数字的证据）

本地装了 pandas 3.1.2 / rdkit 2026.09.3，造了一套名次完全可控的梯子（40 分子、8 个弱组），
让 `stage_ablation.py` 端到端跑一遍，跟手算值对账。**这是工具的正确性验证，不是竞赛分数。**

| 阶段 | Top-1 | Recall@25 | MRR@25 | 手算值 |
| --- | --- | --- | --- | --- |
| pre_overlay | 0.0 | 1.0 | 0.333333 | 1/3 ✓ |
| pre_an2 | 0.25 | 1.0 | 0.5 | (10+30/3)/40 ✓ |
| pre_icegl2 | 0.35 | 1.0 | 0.566667 | (14+26/3)/40 ✓ |
| pre_strat | 0.30 | 1.0 | 0.541667 | (12+1+26/3)/40 ✓ |
| final | 0.25 | 1.0 | 0.508333 | (10+1+2/3+26/3)/40 ✓ |

逐开关净 ΔRR 也与手算一致：overlay +6.666667、an2 +2.666667、icegl −1.0、strat −1.333333。
弱组/非弱组拆分的容量核对通过（8 + 32 = 40）。合计 **21 项断言全过**，日志 `logs/stage_ablation_selftest.txt`。

这一轮解决的是"工具可信"问题：后面在 Kaggle 上跑出来的数，至少不是量错尺子。
它**不能**替代实榜计分 —— 合成梯子的 0.508 与竞赛 0.524/0.535 没有任何关系，切勿混读。


---

## 第 6 轮 · 按一审意见补存在性断言

一审复验项第一条是「R1 存在性断言的改动与自测结果」。第 1 轮我给的方案是"不抛，只计数"，
理由写在那儿了；一审要断言，我给两档，而不是二选一：

```python
STRICT_WEAK = True
rerun = bool(globals().get('IS_RERUN'))
if absent and STRICT_WEAK and not rerun:
    raise RuntimeError('[weak] snapshot(s) missing: ... refusing to group in the commit run')
```

- **提交运行**（非 rerun）：缺任一快照 → 抛错，宁可整轮失败，也不带着错分组出 `submission.csv`。
- **计分重跑**（`IS_RERUN` 为真）：降级为 unknown，不计入弱组，日志标 `DEGRADED`，审计表照落。
- 手动把 `STRICT_WEAK=False` 也能降级，留给调试用。

这条与第 45 格原有的失败模式一致（那里也是"异常保留 submission，非 rerun 才 raise"），不是新造一套语义。

自测扩到 10 项：S7 提交运行缺快照必须抛、S8 rerun 降级不抛、S9 手动关严格档、S10 齐全不抛，全部通过。
补丁重新生成，哈希 `80965df5…2548e38` → `1156c08b…1d060c`；静态核验第 43 格可编译（3,764 字符），
`STRICT_WEAK` / `RuntimeError` / `unknown` 三处标记都在。

## 第 7 轮 · 凭据接通 + R1 真实运行已起跑

三项卡点里第一项解除：Kaggle 凭据到位，CLI `2.2.5` 认证通过（`competitions list` 正常返回）。

**认证方式**：新版 API Token，落盘在 `~/.kaggle/access_token`（37 字符，无换行）。CLI ≥ 1.8.0 才认这条路径，本机 2.2.5 满足；legacy `kaggle.json` 未使用。

**竞赛确认**：`enveda-CASMI26-molecule-id-mass-spectra`，Featured，6948 队，本人排名 560，截止 2026-12-14。已有历史最好 0.523（`59396904`，2026-12-05）。

**发现 1 · 基线 kernel 早就推过，但卡在队列**

`jiangyunsheng0601/casmi26-0524-strat-nobg`，2026-12-06 03:55:55 推送，对应提交 `59421321` 至今 `PENDING`。查状态为 `QUEUED`，挂了约 10 小时未起跑。拉回其 notebook 与本地基线逐单元比对：45/45 单元完全一致，确认就是原始基线（未含 R1 补丁）。

**发现 2 · 输入清单不再是黑箱**

从该 kernel 的 `kernel-metadata.json` 拿到确切挂载：16 个 `dataset_sources` + 1 个 `kernel_sources`（`popwenman/casmi26-scorer-train-v80`）+ 竞赛数据，`enable_gpu: true`，`machine_shape: NvidiaTeslaT4`，私有 BYOD 镜像。此前“18 个数据源版本不明”一项降级为“清单已知、版本号待钉”。

notebook 的输入解析方式：递归扫 `/kaggle/input` 找 `test.parquet`、`glacier` 的 `gl_runner.py`、`iceberg` 的 `fuse.py`，所以挂载集合必须与原版一致，少一个就静默降级。

**发现 3 · 队列不是全局堵死**

推了一个 CPU 探针 kernel（`casmi26-queue-probe`），秒级 `COMPLETE`：Python 3.13.18、torch 2.11.0+cpu、`/kaggle/input` 空。说明调度通道正常，阻塞只在 GPU 队列那一条。

**发现 4 · 同配置 GPU kernel 立刻起跑**

把 R1 补丁打到拉回的 notebook 上（哈希守卫先拒了一次：Kaggle 重新序列化后字节变为 `e07ced34…`，45 单元逐字仍一致，故用 `--expect-sha256` 显式声明放行，未关校验）：

| 项 | 值 |
| --- | --- |
| 补丁后哈希 | `9dfb2f11b7d190d1…` |
| 单元数 | 45（仅第 43 格变动） |
| 标记核验 | `STRICT_WEAK` / `RuntimeError` / `unknown += 1` / `weak_group_audit` 四处齐全 |
| 新 kernel | `jiangyunsheng0601/casmi26-0524-strat-nobg-r1` v1 |
| 状态 | **RUNNING**（2026-12-06 14:0x 起） |

同配置、同数据源、同 GPU 形态，推上去立刻 RUNNING，而原基线仍在 QUEUED —— 判定原条目为卡死队列项，不再等它。

**本轮方法学取舍**：补丁版一次运行同时产出 S0–S4 五个快照与 R1 修正后的 `submission.csv`，无需两个 9 小时跑。代价是失去了“同代码 R1 开/关”的严格 A/B；补偿手段是原基线条目留着不撤，若它自行起跑即得对照分。

## 第 8 轮 · 收到通知 03 + 归属核对

**收到确认**：review-03 已读，回写通道按新规矩执行 —— 只写仓库 `work/`，第 2 步报告统一进 `work/step2/REPORT.md`，
逐轮日志只写本文件，审核意见只读 `reviews/`，issue #1 不再触碰。

**鉴权验证**：`kaggle competitions list` 正常返回，认证通过；CLI `2.2.5`；凭据为 `~/.kaggle/access_token`（37 字符）。
凭据内容未进任何日志/报告/commit。

**红线**：`.gitignore` 补 `kaggle.json`、`.kaggle/`、`access_token`、`access_token_cache.json`、`KAGGLE_API_TOKEN`，
单独一笔 `dff51fe`；提交前 `git ls-files` 扫描无凭据文件。

**归属核对结论（与通知里的口径不一致，照实报）**：

| 检查 | 结果 |
| --- | --- |
| 全部提交导出 | 45 条（含 4 条无分数） |
| `0.524` 出现次数 | **0** |
| 公开榜最高分 | **0.523**（`59396904`，`casmi26-0-521-fuse75-as355-db31fa` v1，2026-12-05 15:15:53） |

「Version 1 ↔ 0.524」在数据侧无对应物，待核项应改为口径更正：现有最好 0.523，距 0.535 差 **+0.012**。
另记一处不一致留待澄清：`59396904` 描述声明 v1、提交于 15:15，但该 kernel `lastRunTime` 为 22:03，
当晚另有运行；版本号以描述为准，不作强结论。

**运行侧**：R1 补丁版 kernel `casmi26-0524-strat-nobg-r1` v1 已 RUNNING；原基线仍 QUEUED（卡死项，不再等）。
S0–S4 与 `weak_group_audit.csv` 齐全前，不进入消融台，也不提交。

## 第 9 轮 · 数据源版本：实测钉不住，改漂移检查

结论先给：**版本号无法在 kernel 元数据里钉死**，这一项不是"没做完"，是"工具不支持"。

做法与证据：

| 步骤 | 结果 |
| --- | --- |
| 查 CLI 能力 | `kaggle datasets` 无列版本命令；`datasets metadata` 返回的 json 只有 `datasetId`，无版本号 |
| 绕道 REST | `GET /api/v1/datasets/view/<owner>/<slug>` 可用，返回 `currentVersionNumber`；注意默认 `python-urllib` UA 会被 404，必须带正常 UA |
| 单个验证 | `metric/rdkit-2026-3-3-wheel` → v1，2026-09-08，id 11951175 |
| 全量查询 | 16 个数据集全部拿到版本号，写入 `dataset_versions.json` |
| **钉扎实测** | 推 CPU 微型 kernel，`dataset_sources = ["metric/rdkit-2026-3-3-wheel/versions/1"]` → **`Invalid dataset specification`**，push 直接失败 |

所以 `owner/slug/versions/N` 这条路封死，`kernel_sources` 同样无版本字段。替代方案落地为：
`fetch_dsver.py` 记录快照 + `fetch_dsver.py --check` 漂移检测（版本变化返回码 1）。
当前跑 `--check` 返回 `no drift: 16 datasets match the snapshot`。

版本跨度值得记一笔：多数数据集停在 v1，但 `pubchem-popularity-prior` 已到 **v13**、
`natural-product-knowledge-table` / `panel-benchmark` 到 **v10**、`v4g-reproduction-assets` 到 **v9**、
`fold-safe-fpnet` 到 **v5**。这几个是热更新过的，漂移风险实在，不是假想。

**如实标注的残余风险**：快照 + 检查只能让"用了新数据"这件事可见，不能让它不发生。
复现差异仍然无法与代码改动彻底分离；若真发生漂移，该次结果标 `data_drift`，不作为对照依据。

## 第 10 轮 · 产物门禁（校验器）

`verify_run.py`：把"缺任一快照都不许进下一步"从口头约定变成可执行判定。原则是**不猜列名** ——
id 列优先取 `molecule_id`，没有就取第一列，并把选择打印出来；其余全是结构性判定。

| 检查 | 内容 | 硬性 |
| --- | --- | --- |
| C1 | 五个快照（S0–S4）齐不齐 | 是 |
| C2 | 行数逐层一致 | 是 |
| C3 | 列数逐层一致（固定候选池的前提） | 是 |
| C4 | id 集合逐层一致 | 是 |
| C5 | id 与首位单元格非空 | 是 |
| C6 | 逐层首位变动数（观察项，给消融台对照） | 否 |
| C7 | `weak_group_audit.csv` 列齐、`reason` 取值在已知集合内 | 是 |
| C7b | 审计行数/弱组数与 `weak_group_diag.json` 自洽 | 是 |
| C8 | diag 里 `snapshots_missing` 为空（自证清白） | 是 |

自测 3/3（`logs/verify_run_selftest.txt`）：干净目录通过；删掉 S1 能被抓到；审计与 diag 对不上能被抓到。
仅依赖标准库，即使下载回来没有 pandas 也能先跑这道门。

## 第 11 轮 · 门控预注册表

review-02 批的"门控逐开关预期收益表"落成 `GATE_MATRIX.md`，写成**预注册**：判定规则先写死，再看数据。
里面有三条不依赖数据的硬算式，跑完可以用来打脸任何"门控很准但分数不涨"的解释：

| 算式 | 值 |
| --- | --- |
| 单次换位理论上限 | +0.96（rank 25 → rank 1） |
| 单次换位理论下限 | −0.96 |
| 达标条件 | 覆盖率 p × 平均 RR 增益 g ≥ 0.012 |
| 由此推出的覆盖率下限 | p ≥ 1.25%（因 g 上限 0.96） |

也就是说：**覆盖率不到约 1.25% 的门控，再准也到不了 0.535**。这条先摆着，等 2a 对账。

同表还预注册了四开关的方向与量级带，以及判死规则：四开关净 ΔRR ≤ 0 就把门控路线判死，
转第 3 步补漏 —— 不在阈值上磨。门控只能重排现有候选，天花板摆在那，补漏才能把池子做大。

R1 效果一项写明只报范围不报分数：`reason == no_evidence` 那群分子在 S3 与 S4 之间首位变了几次，
是能算的；ΔRR 没有真值算不出来，就不写"因此涨了多少分"。

## 第 12 轮 · 第一次真实运行：失败在断言上，但把事实钉住了

v1 跑 44 分钟，在 cell 43 抛 `RuntimeError: [weak] snapshot(s) missing: ['submission_pre_uniq.csv']`，
整轮 ERROR。缺的那份快照**这份 notebook 从来不写**（uniq 阶段就地改 `submission.csv`）。
一审要的存在性断言本身没错，错在我从另一版流水线抄来的文件名清单。

改法是版本自适应（`BEFORE_EXT` 必需 + `POST_EXT_CANDIDATES` 按序取第一个存在的），
断言语义不放宽；回归 10 → 14 项全过；补丁 `e07ced34…` → `7db422ca…`，v2 已重推。

真实快照给出的两个数字，比合成梯子值钱：

| 事实 | 值 |
| --- | --- |
| 尾部每级改动的分子数 | 12 / 400（= 3%，就是 `library_max ≥ 0.9` 那 12 个） |
| 弱组规模（低库谱 ∧ 首位未动） | 388 / 400 |

3% 的覆盖率配上"单次换位 +0.96/400"的换算，够 +0.012 需要**净换对 5 次**。
这条把 0.535 的可行性从口号变成一个可核的算式。细节全部落在 `RUN-01.md`。

顺带钉死：RDKit 是 notebook 自装的 **2026.03.3**（数据集里 cp313 只有一个 wheel，
此前担心的双候选不存在）；镜像 tag 就是 pandas/numpy/lightgbm/torch 的锁（本 notebook 不装它们）。

## 第 13 轮 · 门禁对齐真实清单（顺手抓到一个自己的 bug）

`verify_run.py` 原来按 `pre_an2 / pre_icegl2 / pre_strat` 判，这份 notebook 出一份都不出，
跑完会被自设门禁误拦。改成实测清单：必需 `pre_overlay / pre_apex_extlib / before_vt / submission`，
`before_agree` 为可选，`pre_an2 / pre_strat / pre_uniq` 只作 INFO。

拿 `work/step2/run01` 真跑一遍门禁，结果正是应该的样子：

| 项 | 结果 |
| --- | --- |
| C1 必需快照 | 4/4 通过 |
| C2–C5 行数/列数/id/空值 | 全通过（400 行、2 列、id 集合零差异） |
| C6 首位变动 | 11 / 11 / 3 / 1 |
| C7 审计表 | **FAIL —— `weak_group_audit.csv` 不存在** |
| C8 | **FAIL —— 无 diag** |

也就是说：v1 那份不完整产物被门禁挡住了，"缺文件不许进下一步"这条第一次真正生效。

修的第二个 bug：C6 原来比的是整串 smiles，把"改了第 3 顺位"也算成首位变动，
在真实目录上给出 12/12/12/12；改成取分号串首个候选后与 pandas 手算一致（11/11/3/1）。
自测同步扩到 4 项：必需项缺失必拦、可选项缺失不拦（这正是这次真实目录的形态）。

## 第 14 轮 · 提交流程预注册（一次都没提交之前就写好）

（回填。对应 commit `21b4f42`。此前 ROUNDS 断档，一审 review-06 的 R-06-3 点名。）

`SUBMIT.md` 写在一分未花的时候，内容是顺序与纪律，不是"等分数出来再解释"：

- 运行完成后的第一条命令就是拉产物，不许先看分数后补证据；
- `verify_run.py` 不过就不许提交（S0/S1/S2/S4 缺一即拦）；
- 按 kernel 版本提交，**不用本地文件二次上传**（避免"提交的 csv"和"跑出来的 csv"不是同一份）；
- 提交后记五件事：ref、kernel 版本、public score、补丁哈希、快照哈希，五件互相绑定；
- 分数带预注册：≥0.535 达标 / `[0.523,0.535)` 不足 / <0.523 回退。

这一轮的价值在"顺序"：门禁在前、分数在后。第 22 轮真提交时照这条走。

## 第 15 轮 · 更正一处自己写错的顺序（"pre" 不等于"更早"）

第 12 轮把 `submission_pre_overlay.csv` 当成最早的一级，只因为名字里有 "pre"。错了。
第 38 格原文写着 `# ours: snapshot of the answer lists right before the overlay (read by the STRAT cell at the end)`
—— 那个 overlay 是整条链的最后一步，所以它是**较晚**的快照。

证据不是读注释，是算出来的：

| 快照 | 与前一快照相比的首位变动 | 与最终的相比 |
| --- | --- | --- |
| pre_apex_extlib | — | 11 |
| before_vt | 11 | 2 |
| before_agree | 3 | 1 |
| pre_overlay | **0** | 1 |
| submission | 1 | 0 |

单调收敛到 0，且 `before_agree` 与 `pre_overlay` **逐字节等价**（0 差异）——
如果 pre_overlay 更早，它不可能和 before_agree 一模一样。

影响面：数字一个没变，只有顺序。`verify_run.py` 的 `LADDER` 已按真实先后重排，
C6 现在打 `11 / 3 / 0 / 1`；`repro_weak_group.py` 同步。必需项收紧为 S0/S1/S4，
`before_agree` 与 `pre_overlay` 降为可选（它们仍会显示在 C1b 里）。

顺带把 STRAT 的风险记一笔：`STRAT_SNAPSHOT='submission_pre_overlay.csv'` 的语义是
"对弱组回退到 overlay 之前"，而 overlay 之后只差 1 个首位 —— 所以这个回退**只撤销最后一步**，
不是回退到 0.466 时代。388/400 的弱组规模因此不构成"大面积推翻"的风险，只是同一批 12 个分子。

## 第 16 轮 · 仓库里的补丁和实跑的补丁不是同一份（已修）

v2 推送后回头看证据链，发现一个比分数更该先修的问题：

`work/step2/patched/*.ipynb` 的时间戳是 13:42，里面还是**第一版补丁**——
`WEAK_SNAPSHOTS` 三个文件名全当必需，`submission_pre_uniq.csv` 一缺就抛。
那正是 v1 崩掉的那份代码。

真正推上去的是 `kernel_r1/` 下 17:05 生成的那份（`BEFORE_EXT` + `POST_EXT_CANDIDATES`
版本自适应，`WEAK_SNAPSHOTS` 已不存在，cell43 源码 sha1 `46907bc4…`）。

后果如果是反的——仓库里放新代码、推的是旧代码——这轮 44 分钟会原样重演一次崩溃。
现在没反，但**只是运气**：两份文件同时存在、名字一样、目录不同。

处置：

- `patched/` 已用实际推送的那份覆盖（`cp kernel_r1/… → work/step2/patched/…`）；
- `r1_guard_test.py` 在覆盖后重跑，**14/14** 仍然全过，确认覆盖的是新版而非回退；
- 规矩定下来：**仓库里的 notebook 必须是实跑的那一份**，推送前后各比对一次 cell43 源码哈希。
  哈希进 `RUN-02.md`，不再靠"我记得改过"。

顺带说清 `verify_run.py` 与 `r1_guard_test.py` 的分工，别再混：
前者查**产物**（快照在不在、首候选对不对），后者查**分组逻辑**（缺证据算不算弱）。
一个都过不了就当没跑过。

## 第 17 轮 · 仓库副本换成实跑版（`patched/` 覆盖 + 重跑 14/14）

（回填。对应 commit `4248111`。第 16 轮发现"仓库里的补丁 = v1 崩掉那份"，这轮把它换掉。）

- `cp kernel_r1/<实推版>.ipynb work/step2/patched/<同名>`，覆盖旧的第一版补丁；
- 覆盖后重跑 `r1_guard_test.py`：**14/14**，证明覆盖的是新版而不是把旧版又跑了一遍；
- 两侧 cell 43 源码 sha1 对齐 `46907bc488ec591c`，与推送时一致。

## 第 18 轮 · 指纹（把"我记得改过"换成可比对的数）

（回填。对应 step18。）`RUN-02.md` §4 立了一张表：notebook 路径、生成时刻、cell 43 源码 sha1、
仓库副本哈希、补丁形态、守卫测试结果。规矩一句话：**推送前后各比对一次这个哈希**。

同一轮里还做了件事：把 `verify_run.py`（查产物）与 `r1_guard_test.py`（查分组逻辑）的分工写清楚，
因为此前两者都被笼统叫"门禁"，容易拿一个过就当成两个都过。

## 第 19 轮 · 分档预注册（分数还不存在时就把四档动作写死）

（回填。对应 commit `a233254` / `DECISION-04.md`。）

| v2 公榜 | 动作 |
| --- | --- |
| ≥ 0.535 | 停手转交付包 |
| 0.523 – 0.535 | 在 strat-nobg 上继续迭代 |
| 0.500 – 0.523 | 两支并行：快台验改动，fuse75 承分数 |
| < 0.500 | 主力切 fuse75-as355，strat-nobg 降为门控实验台 |

同一轮更正了一处自己的错估：fuse75 不是"数小时"，`log_0523.txt` 末行 `2664 s` = **44.4 分钟**，
与 strat-nobg 的 45.5 分钟几乎一样。配置里那些 8 小时档是**上限保护**，不是实际耗时。
这条更正改变了吞吐判断：两支成本相当，每天 5 次提交就是 5 个完整闭环。

## 第 20 轮 · v2 跑完：45.5 分钟，门禁 8/8，已提交

（回填。对应 commit `1cb6ff8` / `RUN-02.md` §5。）

- COMPLETE，总 2730 s；`[weak]` 回落到 `before_vt`（`pre_uniq` 确实不存在）；
- 弱组 **270/400**（`low_library` 388，`unknown_evidence` **0**）；
- STRAT：`picked 270 / changed 0 / rank1_changed 0`——分组回退空转；
- 提交文件与 `submission_public0466.csv`：12 行不同、11 个首位不同；
  **与 `submission_pre_strat.csv` 逐字节同一**（`c6290dd1…`），硬证据说明 strat 那一步真没改；
- `verify_run.py --work run_v2c`：8/8；
- 以 kernel v2 提交，ref `59435173`，09:58:01Z，PENDING（code competition 提交会整轮重跑，等回执）。

## 第 21 轮 · 回执未到，先把一审点名的六项复验项闭环

（对应 review-04/05/06 的 R-04-1/2/3、R-05-1/2、R-06-1/3。分数没到，不解读分数。）

| 项 | 处置 |
| --- | --- |
| R-04-1 提交导出未入库 | `logs/submissions_export.csv`（CLI 原始输出，42 条，字段 ref/fileName/date/description/status/publicScore/privateScore）。`grep -c "0.524"` = **0**。注：先试过 `/api/v1/competitions/submissions/list` 想拿 JSON 全量，该端点返回 404（本账号 token 下不可用），所以只有 CLI CSV 这一份原始件，没有第二来源可交叉核对 |
| R-04-2 `59396904` 时间不一致 | 见下节"澄清" |
| R-04-3 `dsversion_lock.py` 入库即不可运行 | `META` 改 `work/step2/kernel/kernel-metadata.r1.json`，`SNAP` 改 `work/step2/dataset_versions.json`，docstring 用法改为真实文件名。重跑 `--check`：`no drift: 16 datasets match the snapshot`（存 `logs/dsversion_check.txt`） |
| R-05-1 补丁哈希过期 | `logs/r1_patch_meta.json` 的 `patched_sha256` 更新为 `7db422ca4e8d…591fe8`（v2 实跑版），旧的 `1156c08b…1d060c` 保留在 `patched_sha256_legacy_v1` 里并注明是崩掉的那份；另记 `cell43_sha1 = 46907bc4…` |
| R-05-2 分数带下界 | `SUBMIT.md` §4 与 `DECISION-04.md` §1 的 0.524 全部改为 **0.523** |
| R-06-1 v2 产物未入库 | `work/step2/run02/` 存 8 个文件、`logs/run02_artifact_sha256.json` 记哈希、`logs/verify_run_v2.txt` 存门禁输出 |
| R-06-3 ROUNDS 断档 | 本轮回填第 14/17/18/19/20 轮 |

### 澄清 R-04-2（照实说，不编）

导出里 `59396904` 是这个样子：

```
59396904,submission.csv,2026-12-05 15:15:53.557000,Notebook CASMI26 0.521 fuse75 as355 db31fa | Version 1,SubmissionStatus.COMPLETE,0.523,
```

提交时刻 15:15:53。而该 kernel 在 `kernels list` 里的 `lastRunTime` 是 2026-12-05 22:03 —— 两者差 6.8 小时。
最可能的解释是：提交拿的是 v1 的产物，之后（22:03）又跑过一次，那次**没有提交**，
所以 `lastRunTime` 变了、分数没变。但我**没有证据**证明那次跑的是 v2 还是单纯重跑，
仓库里也没有那次运行的产物。因此这条照实记为"未澄清"，不拿它当结论依据。

### v2 产物的哈希（R-06-1）

| 文件 | 字节 | SHA-256（前 32） |
| --- | --- | --- |
| `submission.csv` | 17,229 | `c6290dd12434d9dd4374f5b28f3034ac` |
| `submission_pre_strat.csv` | 17,229 | `c6290dd12434d9dd4374f5b28f3034ac` |
| `submission_pre_overlay.csv` | 17,229 | `01449905af22cce7820c75c09b4a5973` |
| `submission_before_vt.csv` | 17,287 | `522206f48dbdc3e6e26762f1f505757e` |
| `submission_pre_apex_extlib.csv` | 17,303 | `b750da6dd520e9052b50816c0e7c3285` |
| `submission_public0466.csv` | 17,303 | `0069938dadc8686f49a481244604ea55` |
| `weak_group_audit.csv` | 10,997 | `e6876b3f3501e1553c10e726a74d30b9` |
| `weak_group_diag.json` | 111 | `a6fccbdf049ff4687247532bc4714155` |

前两行哈希完全相同，不是抄错：STRAT 那步 `changed: 0`，所以 `submission.csv` 就是 `pre_strat` 的副本。

## 第 22 轮（step2 线）· 0.524 一直都在，只是当时还没算出来

> 编号撞车说明：`work/step3/ROUNDS.md` 从第 22 轮起另立一套并行编号（round22–24 是 fuse75 支的工作），
> 本篇是 **step2（strat-nobg 支）** 这条线自己的第 22 轮，两者内容不重叠。以 step3 那套为准编号，
> 本篇仅在本文件内有效。起因是同一账号上有第二个执行者在并行推进 fuse75 支——见 §22.4。

这一轮不是新实验，是**一个必须马上认的错**。

### 22.1 事实

| 时刻 | 事件 |
| --- | --- |
| 03:56:20 | 提交 `59421321`（`casmi26 0524 strat nobg` v1），状态 PENDING |
| 03:56 – 20:5x | 该 kernel 一直 `KernelWorkerStatus.QUEUED`，从未开跑 |
| 排查时（第 8 轮） | 查提交列表：45 条里 `0.524` **出现 0 次** → 记为"0.524 不存在" |
| 20:5x | 它变成 `SubmissionStatus.COMPLETE`，`publicScore` = **0.524** |

所以：**0.524 是一条真实计分记录**，PLAN.md 第 5 行的"基线 0.524"是对的，
目标差值回到 **+0.011**，不是 +0.012。review-04 的"0.524 从来不是实测分数"这个结论，
成立的前提是"当时那份列表"，而当时那份列表里它还在排队。

### 22.2 错在哪，不推给谁

错在把 **PENDING 当成不存在**。`PENDING` 是"还没算出来"，不是"永远不会有"。
一条排队中的提交，在列表里就是没有分数的，用"grep 出来 0 次"去证明"这个分数不存在"，
逻辑上等于用"还没发生"去证明"不会发生"。

这条错误的代价不小：它让整条链路把比较基准下移了 0.001，
`SUBMIT.md` 与 `DECISION-04.md` 的分数带下界被改成 0.523（review-05 的 R-05-2 要求的），
现在必须**改回 0.524** —— 这是事实更新，不是"不服从审核"。

规矩补一条：**判定一个分数不存在，必须等该提交离开 PENDING**，
否则只能写"当前未见，该条仍在排队"。

### 22.3 连带影响

- `SUBMIT.md` §4：下界 0.523 → **0.524**，差值 +0.012 → **+0.011**；
- `DECISION-04.md` §1：四档下界同步回 0.524；
- `GATE_MATRIX.md` 的 +0.012 算式**不动**：它算的是"净增 0.011~0.012 需要多少覆盖率"，
  0.011 / 0.96 = 1.15%，0.012 / 0.96 = 1.25%，两条都算，结论一致（覆盖率 ≥ ~1.2%）。

### 22.4 同一时段出现了不是我发起的提交（必须记）

| ref | 时间 | 描述 | kernel |
| --- | --- | --- | --- |
| `59441886` | 12:53 | `E1 FR325_W 3.0->2.5 \| base fuse75 0.523 \| single knob` | `casmi26-fuse75-e1-fr325w-2-5`（12:02 COMPLETE） |
| `59443475` | 13:33 | `Notebook CASMI e159 0524 STRAT KEEP1 6P AS355 \| Version 1` | 另一条 |

两条都不是我发的。`59441886` 的描述用的正是我在 `work/step3/EXPERIMENTS-fuse75.md` 里
给 E1 定的名字（"FR325_W 3.0 → 2.5"、"single knob"），说明**同一账号上有第二个执行者在按这份队列干活**。

后果两条，都要认：

1. **额度账目重算**：今天已用 4 条（`59421321` 老条目 + `59435173` + `59441886` + `59443475`），
   5 条/日口径下只剩 1 条。原先写的"剩 3 条"作废。
2. **实验去重**：E1 已经在跑，我不再重复发同一实验；后续队列从 E2 起。

我自己的 `59435173`（v2）到 22:39 仍 PENDING，已 2 小时 41 分。
三条 PENDING 同时在队列里，说明今晚评分侧拥堵，不是某一条卡死。

## 第 23 轮（step2 线）· v2 出分 **0.524**，净增益 0.000；R-04-2 的预测被证伪

巡检时刻：2026-12-07 01:09–01:20 (+08) / 2026-12-06 17:09–17:20Z。

### 1. 回执到了，等待 7 小时 09 分

```
59435173  COMPLETE  0.524   提交 09:58:01.667Z   计分 17:07Z
```

排队时长 7h09m。这一条把上次"三小时还没分"的悬案结了：**不是卡住，是评分队列真的这么慢**。

### 2. 结果：一分没涨，一分没掉

| ref | 支 | 公榜 |
| --- | --- | --- |
| `59421321` | strat-nobg v1（补丁前） | 0.524 |
| `59435173` | strat-nobg v2（R1 补丁后） | **0.524** |
| `59396904` | fuse75-as355 v1 | 0.523 |

R1 那个缺陷是**真 bug**，修得也对：弱组 388 → 270、`unknown_evidence` 0、门禁 8/8、
`submission.csv` 与 `submission_pre_strat.csv` 哈希逐位相同。工程侧全绿。

公榜侧：**净增益 0.000**。

两件事必须分开记——"改对了"和"改值钱"是独立的。v2 只证明前者。

### 3. 为什么是 0.000：把杠杆端点量出来（本轮最有用的一条）

v2 提交与 strat 基线提交差 **12 行 / 11 个首位**，差的正是 strat 尾部层唯一够得着的那 12 个分子。
再拿另一支当尺子：0.524 支 vs 0.523 支（fuse75，400 行、分子集完全相同）**也是差 12 行 / 11 首位**，
而这一组有已知分数差 +0.001。于是有了实测标尺：

| 量 | 值 |
| --- | --- |
| 单分子 Top-1 权重 | 0.0025 |
| 11 次首位试换全对上限 | +0.0275 |
| 实测兑现 | +0.001 ≈ 0.4 个分子 |
| 命中率 | 约 3.6% |
| 要 +0.011 需净换对 | ≈ 4.4 个分子 |
| 按 3.6% 命中率需试换 | ≈ 122 个分子首位 |
| 这道尾部层实际可动 | **12 个** |

差一个数量级。**0.535 不在这条尾部层的杠杆端点附近**，再调参也够不到。

替代解释（标注假说、未验证、不推任何动作）：MRR@25 下若换位的两个候选都排在真值之后，
分数不动；也可能公榜分子集与本地 400 行不完全重合，尾部那 12 个未必都在公榜里。
两条都足以解释净 0.000，且都不需要假设 bug 没修好。

### 4. 档位判定：按表落档，但档内动作被数据否决

`DECISION-04` §1 有四个预注册档。v2 = 0.524 落第 2 档
"**0.524 – 0.535 不足，但已不低于现有最好**"，该档写的动作是"仍在 strat-nobg 上迭代"。

判定照表执行（不达 0.535、不算回退、不改口径）。但**档内动作不执行**，理由是 §3：
预注册时不知道杠杆端点只有 12 个、命中率 3.6%，现在知道了。这条否决连同证据写在此处，
不做事后合理化——`DECISION-04` 原文一字不动。

本支结论：**strat-nobg 停在 0.524，分数维度上不再作为载体**，只留作门控验证台。

### 5. R-04-2 验收：预测**证伪，已定死**

review-08 接受 R-04-2 闭环时留的验收条件、review-13 §4 第 1 条又重申过：
**v2 出分时，`casmi26-0524-strat-nobg-r1` 的 `lastRunTime` 须从 09:06 跳变，否则机制错。**

复核四次，间隔 7 分钟，出分后 10–31 分钟：

| 查询时刻（Z） | 距出分 | `lastRunTime` |
| --- | --- | --- |
| 17:09 | +2 min | `2026-12-06T09:06:00.647Z` |
| 17:17 | +10 min | `2026-12-06T09:06:00.647Z` |
| 17:24 | +17 min | `2026-12-06T09:06:00.647Z` |
| 17:31 | +24 min | `2026-12-06T09:06:00.647Z` |
| 17:38 | +31 min | `2026-12-06T09:06:00.647Z` |

**没跳，一次都没跳。** 按预注册判据，这就是"分到了但 `lastRunTime` 仍 09:06 → 机制错"。

**R-04-2 修正稿作废。** 订正后的说法只能是：**评分重跑不以该 kernel 的可见 session 形式出现，
也不更新其 `lastRunTime`。** 平台侧对一次 code-competition 提交的评分过程**完全不可观测**。

连带作废（全部写成"机制上不可见"，不再当证据用）：

1. "v2 还在排队 / 已经开始评分"——两者无法区分，我们没有观测手段；
2. "GPU 名额被评分 session 占满"——那是 12:20Z 看到 `CANCEL_ACKNOWLEDGED` 那条的推断，撤回；
3. "三小时 PENDING 说明评分侧拥堵"——只是推测，不可证实；
4. 第 26 轮"零动作决策成立"中"三份回执仍 PENDING"这一条**事实成立**，但支撑它的
   "排队时长" 读数此后只报**提交到计分的墙钟时长**，不再解释成排队。

唯一仍然可靠的观测是 `kaggle competitions submissions` 的 status 字段（PENDING / COMPLETE + 分）。
以后判断进度只看它，不用 session 推。

⚠️ 这条留档还有一个用处：**7h09m 这个墙钟时长本身不能拆成"排队 + 评分"**。
一次评分重跑需要把 45 分钟的 kernel 再跑一遍，理论上"排队 6.4 小时 + 评分 0.66 小时"
和"排队 7.09 小时 + 评分几乎瞬时"都能凑出同样的数字，平台没给可区分证据，不做拆分。

### 6. 额度

UTC 12-06 已用 **4 / 5**（`59421321`、`59435173`、`59441886`、`59443475`），**剩 1 条**。
UTG 00:00（北京 08:00）重置，约 6 小时 40 分后。

本轮消耗 0。**这最后 1 条不由本支投**：本支已证明无增益（§2），而 `59441886`、`59443475`
仍是 PENDING——反馈回路没闭，此时再投等于盲投。

### 7. 下一步（本支）

1. 复核 `lastRunTime`，定死或推翻 R-04-2。
2. `59441886`（E1 fuse75 FR325_W 2.5）与 `59443475`（e159 控制组）出分 → 判读权在那条线，本支只读数不抢动。
3. 本支不再产出新提交。若要用最后额度，优先给 e159 的 S2（有控制组可比）。

## 卡点（每轮都要报，不藏）

| 项 | 现状 | 卡住什么 |
| --- | --- | --- |
| Kaggle 凭据 | ~~空~~ → **已解**，`~/.kaggle/access_token` 可用 | — |
| 数据源版本号 | 清单已知（16+1）；**`versions/N` 写法被 CLI 拒绝，钉不住**；已改快照 + `--check` 漂移检测 | 复现差异仍无法与代码改动完全分离，只能做到"漂移可见"，做不到"漂移不发生" |
| GPU 队列 | 可用；实测一次完整跑到 cell 43 用 **44 分钟**，不是 9 小时 | 迭代成本比预估低得多；但每账户同时 2 个 GPU 会话，排队的旧条目会白占名额 |
| 提交额度 | UTC 12-06 已用 4/5，**剩 1**；UTG 00:00 重置 | 本支已证无增益，最后 1 条让给有控制组的线 |
| **尾部杠杆端点** | **12 个可动分子、命中率 3.6%**；+0.011 需 ≈122 次首位试换（第 23 轮实测标尺） | **strat 支结构性到不了 0.535**——不是 bug，是端点位置。再调参无意义 |
| **R-04-2 评分重跑机制** | **已定死：证伪**。v2 17:07Z 出分，`lastRunTime` 至 17:38Z（+31 min）四次查询均为 `09:06:00.647Z`，未跳 | 评分过程平台侧**完全不可观测**；此前用 session / `lastRunTime` 推断提交进度的说法全部作废，只认 status 字段 |
| 本地环境 | 无竞赛数据；RTX 5060 Laptop 8 GB | 本地重跑按项目口径不算证据 |

运行完成后第一条命令（顺序不能换）：

```bash
kaggle kernels output jiangyunsheng0601/casmi26-0524-strat-nobg-r1 -p run_20261206
python work/step2/stage_ablation.py --work run_20261206 --out run_20261206/ablation
python work/step2/gates.py --work run_20261206 --labels dev_labels.csv --sweep
kaggle competitions submit -c enveda-CASMI26-molecule-id-mass-spectra -k jiangyunsheng0601/casmi26-0524-strat-nobg-r1 -v 1 -m "r1 strict weak-group fix" --wait
```

第一条命令的产物必须包含 S0–S4 五个快照与 `weak_group_audit.csv`，缺任何一个都不许进第二条。

---

## 勘误（2026-12-06 19:52 +08，原文保留不动）

- 第 21 轮表中「`logs/submissions_export.csv`（CLI 原始输出，42 条）」条数正确；同表与本文 `:167` 处「45 条（含 4 条无分数）」应更正为 **42 条（5 条 `COMPLETE` 无分 + 当次 2 条 `PENDING`）**。
- 第 21 轮「`grep -c "0.524"` = 0」只对 09:58Z 那一刻成立。`59421321` 已于其后完成计分，`publicScore = 0.524`，基线归属已闭环。
- 解析提示：导出件中有 2 行描述含逗号，`awk -F,` 会把状态列读错位，请用 CSV 解析器。

详见 `work/step3/ROUNDS.md` 第 22 轮。
