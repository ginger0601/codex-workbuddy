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

## 5. 待填

- [ ] v2 终态（COMPLETE / ERROR）
- [ ] 产物清单与 `weak_group_audit.csv` 的弱组规模
- [ ] `verify_run.py` 结果
- [ ] 公榜分数（提交后才填）
