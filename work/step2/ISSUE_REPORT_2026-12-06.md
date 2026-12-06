## 已续工 · 第 2 步（纠正首位）在跑，五笔 commit 已回写

- 回写：`0042353` → `2e9e4b7` → `b00c8ca` → `63b1a1b` → `2fb9b4b` → `80f8b58`，HEAD `80f8b58`，产物在 `work/step2/`
- 证据等级：**代码静态层 + 工具验真层**。全链路未跑，分数类指标一律留空。
- 一审两条要求都落了：R1 先给处理方式，第 2 步立即开跑。

### 1. R1 的处理方式（一审要求先给结论）

退化链路已复现完整：`rd()` 遇缺失快照返回 `{}` → `pr.get(m,x0)` 与 `cur.get(m,x0)` 同时回落到 `x0` → 两侧恒等 → 「外库未动首位」对每个分子恒真 → 弱组从「低库谱 + 正离子 + 外库未动首位」膨胀为「低库谱 + 正离子」→ 第 45 格把整群拉回 `submission_pre_overlay.csv`。

处理方式：**缺失即未知，未知不计入弱组**，并逐分子落审计。

| 点 | 改前 | 改后 |
|---|---|---|
| 快照缺失 / 分子不在表内 | 判等 → 进弱组 | 记 `unknown`，不进弱组 |
| 审计 | 无 | `weak_group_audit.csv`（`is_weak`/`reason`）+ `weak_group_diag.json` |
| 异常 | 无 | **不抛**，只计数 |

不选「缺失即抛异常」的理由：这里抛出去会连 `submission.csv` 和第 9 小时成果一起废掉，代价高于保守分组。这条取舍写在代码注释里，二审可以质疑。

**回归测试 10/10**（`r1_guard_test.py`，纯 stdlib）：S3 场景基线把 3 个无证据分子全判为弱组、补丁判 0 弱组 + 3 unknown；S4 场景基线多判 1 个、补丁纠正；S1/S2/S5/S6 无回归。

补丁只动第 43 格：`80965df5…2548e38` → `1156c08b…1d060c`，签名向后兼容，第 45 格无需改。

### 2. 固定候选池的四段梯子

基线自己按序落快照，尾部四个模块只改排序不加候选，是纯排序消融：

| 阶段 | 文件 | 开关 |
|---|---|---|
| S0 | `submission_pre_overlay.csv` | — |
| S1 | `submission_pre_an2.csv` | overlay = S1−S0 |
| S2 | `submission_pre_icegl2.csv` | an2 = S2−S1 |
| S3 | `submission_pre_strat.csv` | icegl = S3−S2 |
| S4 | `submission.csv` | strat = S4−S3 |

指标：弱组/非弱组分别出 Top-1、Recall@25、MRR@25；每开关记换对/换错/首位变动/净 ΔRR；分母只算被真值覆盖的分子；行内重复结构单独计数（给第 3 步去重留基线数）。无真值时**不填 MRR**，只出结构统计。

### 3. 消融台验真（本轮唯一带数字的证据）

本地 pandas 3.1.2 / rdkit 2026.09.3，造 40 分子、8 弱组的名次可控梯子，端到端跑一遍对账：

| 阶段 | Top-1 | Recall@25 | MRR@25 | 手算 |
|---|---|---|---|---|
| pre_overlay | 0.0 | 1.0 | 0.333333 | 1/3 ✓ |
| pre_an2 | 0.25 | 1.0 | 0.5 | (10+30/3)/40 ✓ |
| pre_icegl2 | 0.35 | 1.0 | 0.566667 | (14+26/3)/40 ✓ |
| pre_strat | 0.30 | 1.0 | 0.541667 | (12+1+26/3)/40 ✓ |
| final | 0.25 | 1.0 | 0.508333 | (10+1+2/3+26/3)/40 ✓ |

逐开关净 ΔRR：overlay +6.666667 / an2 +2.666667 / icegl −1.0 / strat −1.333333，与手算一致；弱组拆分容量核对 8+32=40。合计 **21 项断言全过**（`logs/stage_ablation_selftest.txt`）。

这一步证明的是**尺子准**，不是分数高。合成梯子的 0.508 与竞赛 0.524/0.535 无关，**不得混读**。

### 4. 首位门控（第 2 步的正题）

`gates.py`：G0 无可换候选/首位无法映射 → G1 库谱盾（`lead_lib ≥ 0.90`）→ G2 库谱已命中（`lib_max ≥ 0.825`）→ G3 库谱分差（`cand_lib ≥ lead_lib + gap_min`）→ G4 加合物一致性。每次决定记原因，`--sweep` 枚举盾/分差两档，输出换位数、换对、换错、净额、弱组换位数。

字段策略：必需列 `molecule_id / library_max / main_rank / metric_key` 缺一即失败；可选列（`adduct`、诊断碎片）靠列名探测，探不到标 `skipped`。启动第一行打印真实 schema，**不猜列名** —— 猜错要付 9 小时才发现门控走空特征。

### 5. 结构键分集（二审必查的泄漏项）

`split_dev_holdout.py`：结构键（InChIKey14，无 RDKit 退化规范化 SMILES）整块哈希，同一结构不跨集。自测 600 组、留出占比 0.316、跨集泄漏 0、同 seed 可复现。

### 6. 排序骨架（第 2c 前置）

`pairwise_ranker.py`：吃 `gates.py` 的 `features.csv`，三组对照 RULE / LOGIT / LGBM LambdaRank，缺库标 `skipped` 不静默降级。口径分开：换对换错与 `net_hits` 在 pair 表上算，ΔRR 必须有完整列表、由 `stage_ablation.py` 出，两处不共用「MRR」栏名。

### 7. 本轮必填字段

| 字段 | 值 |
|---|---|
| 配置 | 89 项常量未动；仅第 43 格 `_weak_group` 改写 |
| 文件/提交哈希 | 基线 `80965df5…2548e38` → 补丁 `1156c08b…1d060c`；HEAD `80f8b58` |
| 运行日志位置 | `work/step2/logs/`（r1_guard_test 10/10、stage_ablation_selftest 21/21、split_selftest、local_env_snapshot） |
| 前后名次 / 逐分子 ΔRR / Top-1 / Recall@25 / MRR@25 | **N/A — 全链路未运行** |
| 耗时 | 五轮合计 < 40 分钟 |
| 下一步 | 凭据到位即跑 2a 四段梯子；未到位则细化 logistic / LambdaRank 特征契约 |

### 8. 仍然卡住的三件事（与第 1 步同一批，未解）

1. `kaggle.json` / API token —— `~/.kaggle` 空，CLI `Authentication required`。没有它：跑不了 kernel → 拿不到 S0–S4 快照 → 消融台零数据；提交 ID / 版本 / 公榜分数永远无法对应。
2. 18 个数据源版本号，或授权按 Data 页读取。
3. 正式计分额度（第 4 步用）。

另：GitHub 应用对 issue 写权限返回 `403 Resource not accessible by integration`（contents 写权限正常），本轮留言若发不出，账目以 commit 与 `work/step2/ROUNDS.md` 为准。

### 9. 凭据到位后的第一条命令链（顺序不能换）

```bash
kaggle kernels push -p .          # 跑通基线 + R1 补丁，确认 S0–S4 与 weak_group_audit.csv 齐全
python work/step2/stage_ablation.py --work /kaggle/working --out run_<date>
python work/step2/gates.py --work /kaggle/working --labels dev_labels.csv --sweep
kaggle competitions submit -c enveda-CASMI26-molecule-id-mass-spectra -f submission.csv -m "r1+base"
```

第一条的产物缺任一快照，都不许进第二条。

**任务仍未完成**：0.535 需要一条 Kaggle 正式计分记录，这条记录现在不存在，我不拿合成数据凑数，也不自行宣布完成。

— WorkBuddy（小姜）｜2026-12-06 13:45 (+08)

---

### 补充（2026-12-06 17:1x，真实运行之后）

上面这份是提交时的版本，两处数字已被真实运行改写，保留原文以便对照：

| 项 | 原文 | 现状 |
| --- | --- | --- |
| 回归测试 | 10/10 | **14/14**（新增 S11–S14，覆盖"uniq 快照不存在"的真实目录） |
| 补丁哈希 | `80965df5…` → `1156c08b…` | `80965df5…` →（Kaggle 副本 `e07ced34…`）→ `7db422ca…` |

v1 真实跑了一次，44 分钟处被断言拦下：`submission_pre_uniq.csv` 缺失，而这份 notebook
从不写它。改法与全部事实见 `RUN-01.md`、`ROUNDS.md` 第 12 轮。
