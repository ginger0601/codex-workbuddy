# RUN-01 · 第一次真实运行的完整记录（2026-12-06）

对象：`jiangyunsheng0601/casmi26-0524-strat-nobg-r1` v1
结论：**运行失败，失败原因有价值** —— 保住这一点比分数更重要。

## 1. 时间线（UTC，+08 为本地）

| 时刻 | 事件 |
| --- | --- |
| 06:08:54 | push v1，随即 RUNNING（对照：原基线 03:55 推的从当日起一直 QUEUED，已判死） |
| 06:51:34 | cell 43 `_strat()` 抛 `RuntimeError`，整轮 ERROR，用时 2,656 s ≈ 44 分钟 |

流水线本身是通的：日志里 `SUBMISSION READY` 出现过 4 次，`row 400`，`control CUSTOM`，
`V1 rebuilt exactly: the new code reproduces the public 0.466 file row for row`。

## 2. 失败点：我自己那道的严格断言

```
RuntimeError: [weak] snapshot(s) missing: ['submission_pre_uniq.csv']
              -- refusing to group in the commit run; rerun may degrade, the commit run may not
```

一审要求加"存在性断言"，我加了，它第一次开火就打在**一份这份 notebook 从来不写的文件**上。

按文件名逐个探接口，实际落盘的是：

| 文件 | 存在 | 说明 |
| --- | --- | --- |
| `submission.csv` | ✓ 17,229 B | 400 行 |
| `submission_pre_overlay.csv` | ✓ 17,229 B | 窗口 40 overlay 前 |
| `submission_pre_apex_extlib.csv` | ✓ 17,303 B | apex 外库前 |
| `submission_before_vt.csv` | ✓ 17,287 B | VT 前 |
| `submission_before_agree.csv` | ✓ 17,229 B | agree 前 |
| `frozen_candidate_evidence.parquet` | ✓ 29,258 B | 688 行 / 400 分子 |
| `submission_pre_uniq.csv` | ✗ 404 | **本 notebook 不写** |
| `submission_pre_an2.csv` | ✗ 404 | 在 c40，因 c43 抛错未执行 |
| `submission_pre_strat.csv` | ✗ 404 | 在 c45，同上 |
| `weak_group_audit.csv` | ✗ 404 | 抛错在写审计之前 |
| `weak_group_diag.json` | ✗ 404 | 同上 |

`uniq` 阶段是就地改 `submission.csv`，日志只有 `[uniq] {"status": "applied", ...}`，不出快照。
原始清单 `('submission_pre_apex_extlib', 'submission_pre_uniq', 'submission_before_vt')` 是从
另一版流水线抄来的，`pre_uniq` 在这版里是幽灵文件。

## 3. 改法：版本自适应，而不是放宽断言

```python
BEFORE_EXT = 'submission_pre_apex_extlib.csv'                 # 唯一必需
POST_EXT_CANDIDATES = ('submission_pre_uniq.csv',             # 有就用（更贴近外库效果）
                       'submission_before_vt.csv')            # 没有就退到这里
```

- 必需项缺失 且 提交运行 → 仍然抛，断言语义保留；
- 后置快照按候选顺序取第一个存在的，日志打印 `[weak] snapshots before=… after=… fallback=…`；
- 两个后置快照都没有 → 全记 `unknown`，弱组为空，不猜。

回归测试 10 → **14 项全过**：S11 复刻这次真实目录（uniq 缺失、before_vt 在）必须回退且不抛，
S12 只剩 before_vt 仍可选，S13 两个都没有则 None 且提交运行必抛，S14 uniq 在时优先 uniq。

补丁哈希 `e07ced34…` → `7db422ca…`，仍只动第 43 格，v2 已重新推送。

## 4. 用真实快照算出来的东西（第一次，非合成）

### 4.1 尾部每一级只动 12 个分子

顺序不是按文件名猜的：各快照对最终提交的首位差异是 11 / 2 / 1 / 1，单调收敛；
而且 `before_agree` 与 `pre_overlay` **逐字节等价**（0 差异），说明 `pre_overlay`
（第 38 格写的，"right before the overlay"）确实更晚。真实链条：

| 切换 | 行变化 | 首位变动 |
| --- | --- | --- |
| pre_apex_extlib → before_vt | 12 / 400 | 11 |
| before_vt → before_agree | 12 / 400 | 3 |
| before_agree → pre_overlay | 0 / 400 | 0 |
| pre_overlay → submission（strat） | 12 / 400 | 1 |

第一版记录把 `pre_overlay` 当成最早的一级，理由是名字里带 "pre"。那是错的 ——
第 38 格写明它是"overlay 之前的快照"，而那个 overlay 是整条链的最后一步。
数字本身没变，顺序全反了，已在 `ROUNDS.md` 第 15 轮更正，`verify_run.py` 的 `LADDER` 同步改。

动的永远是同一批 12 个 —— 与日志里 `library-hit molecules 12`、各模块 `molecules 12` 对得上，
就是 `library_max ≥ 0.9` 的那 12 个。覆盖率 12/400 = **3%**。

把它套进 `GATE_MATRIX.md` 的算式：单次换位上限 0.96/400 = 0.0024，够 +0.012 需要**净换对 5 次**
（5 × 0.0024 = 0.012）。12 次里对 5 次净额，是可能但不宽松的窗口。这条把"门控很准但分数不动"
这种说法提前钉死了。

### 4.2 弱组在这份数据上几乎是全集

| 指标 | 值 |
| --- | --- |
| 分子数 | 400 |
| `library_max < 0.825` | **388** |
| `library_max ≥ 0.9` | 12 |
| 首位（pre_extlib）== 首位（before_vt） | 389 |
| 弱组（低库谱 ∧ 首位未动，未过滤离子模式） | **388** |

外部库这一轮确实一条没命中（`[apex-extlib] SUCCESS: 0 library matches, 0 Rank-1 promotions`），
所以"首位未动"是真的事实，不是回退出来的假象 —— 这点必须说清楚，否则会被误读成 R1 没修。

推论：`STRAT_GROUP='weak'` 实际上等于对 388/400 施加策略，而不是对一个少数派分层。
这跟"弱组是少数层"的设计假设不符，是下一步要复核的地方（不是本轮能改的，改了就变了配置）。

### 4.3 结构卫生

四级快照全部 400 行、无空行、无行内重复结构、长度均 25。第 3 步去重的基线数是 0。

## 5. 环境事实（顺手钉死，替 R2）

| 项 | 值 |
| --- | --- |
| Python | 3.13 |
| RDKit | **2026.03.3**，来自 `metric/rdkit-2026-3-3-wheel`，notebook 自装（日志 `▶ Official RDKit wheel` / `Official-metric RDKit: 2026.03.3`） |
| cp313 wheel | 该数据集 cp313 只有 **1 个** 产物（`rdkit-2026.3.3-cp313-cp313-manylinux_2_28_x86_64.whl`），此前担心的"两个候选版本"不存在 |
| 镜像 | `gcr.io/kaggle-private-byod/python@sha256:fc720c15…`，与 0.523 那条一致 |
| 运行时长 | 44 分钟到 cell 43（不是 9 小时；"9 小时"是另一版流水线的口径） |

R2 剩下的不确定项只有 pip 侧的 pandas/numpy/lightgbm/torch 版本 —— 本 notebook 不装它们，
用的是镜像自带版本，所以**镜像 tag 就是它们的锁**。这条可以写进第 4 步交付包。

## 6. 仍然没有的东西

真值标签。消融台要的 Top-1 / MRR / ΔRR 一个都算不出，因为 `test.parquet` 无标签。
能做的是结构统计（本轮已做）。要分数只有一条路：把 submission 交上去拿公榜分。

**0.535 依然不存在。**
