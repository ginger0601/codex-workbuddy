# RUN-02 · v2 运行台账（进行中）

对象：`jiangyunsheng0601/casmi26-0524-strat-nobg-r1` v2
本文件只记事实与时间，分数出来之前不写结论。

## 1. 时间线（UTC）

| 时刻 | 事件 |
| --- | --- |
| 06:08:54 | v1 push → RUNNING |
| 06:51:34 | v1 cell 43 抛 `RuntimeError`（严格断言打在幽灵文件 `submission_pre_uniq.csv` 上），44 分钟 |
| 08:5x | `patch_r1.py` 改为版本自适应；`r1_guard_test.py` 14/14 |
| 09:06:00 | v2 push（`lastRunTime` 取此值）→ 立刻 RUNNING，无排队 |

v2 的预期时长按 v1 实测 44 分钟推，落点约 **09:50Z / 17:50 (+08)**。
它不是承诺，只是排期用的估计；状态一律以 `kernels status` 的实际返回为准。

## 2. v1 的残留输出（已核对，不是 v2 的）

17:02 拉了一次 `kaggle kernels output ... -p r1out_c`，落盘 30 余个文件，
时间戳全是 06:53 —— 那是 **v1 被 RuntimeError 打断前**的部分产物。

要点：`r1out_c` 里 **没有** `submission.csv`，也没有 `weak_group_audit.csv`。
这正是 v1 死在写审计之前、从未进入提交段的物证，和 RUN-01 §2 的探针结论一致。
这份目录不能拿去当 v2 的证据用。

## 3. 提交前必须过的门（沿用 ROUNDS.md 末尾）

```bash
kaggle kernels output jiangyunsheng0601/casmi26-0524-strat-nobg-r1 -p run_v2
python work/step2/verify_run.py --work run_v2            # S0/S1/S2/S4 齐 + C1..C8
python work/step2/stage_ablation.py --work run_v2 --out run_v2/ablation
```

`verify_run.py` 不过就不许提交。S4 = `submission.csv`，S0/S1/S2 三级快照缺一即拦。

## 4. 实跑代码的指纹（防止再出现"仓库≠实跑"）

| 项 | 值 |
| --- | --- |
| notebook | `kernel_r1/casmi26-0524-strat-nobg-r1.ipynb`，17:05 生成，17:06 推送 |
| cell 43 源码 sha1 | `46907bc488ec591c` |
| 仓库副本 | `work/step2/patched/…`，同哈希（第 16 轮同步） |
| 补丁形态 | `BEFORE_EXT` 必需 + `POST_EXT_CANDIDATES` 取第一个存在的；`WEAK_SNAPSHOTS` 已不存在 |
| 守卫测试 | 覆盖后重跑 **14/14** |

推送前后各比对一次这个哈希。名字相同、目录不同的两份 notebook 已经坑过一次（第 16 轮）。

## 5. 结果（v2 = COMPLETE）

终态：**COMPLETE**，末行 `2720s` 是 cell 43 那块跑完的时间，总 2730 s ≈ **45.5 分钟**。

### 5.1 本轮日志里的硬事实

```
[weak] snapshots before=submission_pre_apex_extlib.csv after=submission_before_vt.csv fallback=submission_before_vt.csv
[weak] {"molecules": 400, "weak": 270, "unknown_evidence": 0, "low_library": 388, "snapshots_missing": []}
[strat] applied: {"group": "weak", "snapshot": "submission_pre_overlay.csv", "molecules": 400,
                  "weak": 270, "picked": 270, "changed": 0, "rank1_changed": 0, "missing": 0}
```

三条连起来读：版本自适应按设计回落到 `before_vt`（`pre_uniq` 确实不存在，本次产出里也没有这个文件）；
R1 修好后弱组是 **270/400**，`unknown_evidence` 为 **0** —— 没有一条是靠"缺文件当没变"混进来的；
然后 STRAT 对 270 个分子**一个都没改**。

也就是说：这一轮实际生效的改动全部来自 STRAT 之前的层，末尾那道分组回退是空转的。
`changed: 0` 不是失败，是这道策略在本配置下**没有可改的东西**——它把弱组回退到 `pre_overlay`，
而 `pre_overlay` 与 `before_agree` 逐字节等价，能退的余地本来就只有 1 个首位。

### 5.2 提交文件与本 notebook 自称的 0.466 公开文件

| 对比 | 结果 |
| --- | --- |
| 行数 / 分子集合 | 400 / 完全一致 |
| 与 `submission_public0466.csv` 不同行 | **12** |
| 其中首位不同的 | **11** |
| 与 `submission_pre_strat.csv` | 逐字节一致（印证 `changed: 0`） |
| 与 `submission_pre_overlay.csv` | 不同 |

12 行 / 11 个首位，和 RUN-01 §4.1 算出来的尾部规模对得上：
这条 pipeline 能动的地方就是那 12 个 `library_max ≥ 0.9` 的分子。

### 5.3 门禁

`verify_run.py --work run_v2c`：**8/8 通过**（C1/C1b/C2/C3/C4/C5/C6/C7/C7b/C8）。
C6 打出 `S0->S1(vt) 11 / S3->S4(strat) 1`；C7b 审计表 weak=270 与 diag 一致；
C8 `snapshots_missing=[]`。缺的可选项只有 `submission_before_agree.csv`（本轮未单独落盘）。

到这一步，"跑完了"和"跑对了"是两件事，两件都成立。

## 6. 待填

- [x] v2 终态：COMPLETE（45.5 分钟）
- [x] 产物清单与弱组规模：weak 270 / low_library 388 / unknown 0
- [x] `verify_run.py`：8/8
- [x] 公榜分数（已提交，等回执）

## 7. 公榜回执：**0.524**（2026-12-06 17:07Z 计分完成）

```
ref      59435173
提交     2026-12-06 09:58:01.667Z
计分     2026-12-06 17:07Z（排队 7 小时 09 分）
public   0.524
```

### 7.1 结果定性：一分没涨，一分没掉

| 对比对象 | 分数 | 与 v2 的关系 |
| --- | --- | --- |
| `59421321` strat-nobg v1（未打补丁） | 0.524 | **完全同分** |
| `59396904` fuse75-as355 v1 | 0.523 | v2 高 0.001 |

R1 修的是"缺快照当没变"这个 bug，弱组从 388 收到 270、`unknown_evidence` 归零、
产物门禁 8/8 —— 工程上确实修对了。**但公榜上的净增益是 0.000。**

这条要写死在明处：**"改对了"和"改值钱"是两件独立的事**，v2 只证明了前一件。

### 7.2 为什么是 0.000：一个能算的标尺

v2 的 `submission.csv` 与 strat 基线提交只差 **12 行 / 11 个首位**，与 RUN-02 §5.2
记的完全一致——差的正是这道 strat 尾部层唯一能碰的那 12 个分子。

再拿另一支当尺子：0.524 支 vs 0.523 支（fuse75，`experiments/BASE01/baseline_submission.csv`）
同为 400 行、分子集合完全相同，差异也是 **12 行 / 11 首位**。这一组对照有已知分数差：

| 量 | 值 |
| --- | --- |
| 单分子 Top-1 权重 | 1 / 400 = 0.0025 |
| 11 次首位试换全对的理论上限 | +0.0275 |
| 实测分数差（0.523 → 0.524） | **+0.001** |
| 折算净兑现 | 约 **0.4 个分子** |
| 命中率 | 约 **3.6%** |

所以这条尾部层的试换命中率在 4% 量级。要 +0.011：

- 需净换对 `0.011 / 0.0025 ≈ 4.4` 个分子；
- 按 3.6% 命中率，要试换 `4.4 / 0.036 ≈ 122` 个分子的首位；
- 而这道尾部层总共只够到 12 个。**差一个数量级，不是差一点。**

这不是"再调调参就能到"，是**杠杆端点本身就不在 0.535 附近**。

### 7.3 一个待验证的替代解释（不当结论用）

MRR@25 下，若换位的两个候选都排在真值之后，分数不动；若真有 11 次首位互换
落在公榜分子上，正负不会恰好抵消到 0.001 以内。所以还有两种可能：

1. 这 12 个分子的真值秩次都在 25 之外，换位碰不到 MRR@25；
2. 公榜打分用的分子集与本地这 400 行不完全重合（公榜/私榜拆分），尾部那 12 个
   未必都在公榜里。

两条都足以解释"净 0.000"，且都不需要假设 bug 未修好。**标注为假说，未验证**——
验证需要公榜逐分子回执，平台不给。⚠️ 不拿它推任何后续动作。

### 7.4 档位判定（对 `DECISION-04` §1 预注册表）

v2 = 0.524 → 落 **"0.524 – 0.535 不足，但已不低于现有最好"** 档。
该档预注册的动作是"仍在 strat-nobg 上迭代"。

**但按 §7.2 的实测标尺，这条动作应当被数据否决**：那条尾部层只有 12 个可动分子，
命中率 4%，靠它在 0.524 上要 +0.011 需要 122 个试换位。预注册时不知道杠杆端点有多小，
现在知道了。所以：

- 档位判定照表执行（不达 0.535，不算回退，不改口径）；
- 档内动作**不执行**，理由与证据写在此处，不做事后合理化；
- 本支（strat-nobg）在分数维度上**停在 0.524**，后续只作门控验证台，不再作为分数载体。
