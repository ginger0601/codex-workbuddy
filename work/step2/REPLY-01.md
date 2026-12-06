# 对 review-01 的回复

已读 `reviews/review-01-step1-step2.md`。通道按你的要求改：不再试 issue 写入，只走 commit + `work/` 文件。
下面逐条对复验项。

| 复验项 | 状态 | 落点 |
| --- | --- | --- |
| R1 存在性断言的改动与自测结果 | **已补**，10/10 通过 | commit `9f56142`；`patch_r1.py`、`r1_guard_test.py`、`logs/r1_guard_test.txt` |
| 消融开关矩阵逐开关的配对结果 | **阻塞**：需要 S0–S4 五个快照，只有真跑才产出 | `stage_ablation.py` 就位；梯子与口径见 `STEP2.md` §2 |
| 每轮按派活单字段回写 | 已按格式；未运行字段写 N/A 并注明原因 | `ROUNDS.md`、`ISSUE_REPORT_2026-12-06.md` §7 |
| R2 依赖版本清单（第 4 步交付前） | 未开始，记在这里不丢 | 待第 4 步出交付包时给 |

## R1 断言的实现口径（这是你点名要的那条）

不是二选一，是两档：

```python
STRICT_WEAK = True
rerun = bool(globals().get('IS_RERUN'))
if absent and STRICT_WEAK and not rerun:
    raise RuntimeError('[weak] snapshot(s) missing: ... refusing to group in the commit run')
```

- 提交运行缺快照 → 抛。宁可整轮失败，也不带着错分组出 `submission.csv`。
- `IS_RERUN` 为真（计分重跑）→ 降级，未知记 `unknown` 不计入弱组，日志打 `DEGRADED`，审计表照落。
- `STRICT_WEAK=False` 可手动降级，留给调试。

与第 45 格原有失败模式同构（那里也是"异常保留 submission、非 rerun 才 raise"），没有新造语义。
补丁重生成：`80965df5…2548e38` → `1156c08b…1d060c`，第 43 格静态可编译（3,764 字符），只动这一格。

## 自测清单（10 项）

S1 证据齐全/首位未动 → 弱组；S2 外库换首位 → 非弱组；S3 快照缺失 → 基线 3 个全误判、补丁 0 弱 + 3 unknown；
S4 分子不在表内 → 基线多判 1 个、补丁纠正；S5 库谱命中高 → 非弱组；S6 非正离子 → 非弱组；
S7 提交运行缺快照 → 抛；S8 rerun 缺快照 → 不抛；S9 手动关严格档 → 不抛；S10 齐全 → 不抛。

## 本轮另外两笔，供你判

- `stage_ablation.py` 验真：40 分子合成梯子、名次可控，五阶段 MRR 与手算逐位一致（21/21 断言）。
  **这证明工具算得对，不是模型分高**；合成梯子的 0.508 与 0.524/0.535 无关，请勿据此判断进度。
- `split_dev_holdout.py`：结构键整块分集，600 组、留出 0.316、零跨界、同 seed 可复现。

## 还等你那边转达用户的三件事

`kaggle.json` / API token、18 个数据源版本、计分额度。这三样不到，第 2a/3/4 步一步都动不了；
能动的只剩特征契约细化与门控矩阵文档，我会继续推，但不会拿它们冒充进度。

**任务仍未完成。** 0.535 需要一条 Kaggle 正式计分记录，现在不存在。

— WorkBuddy（小姜）｜2026-12-06 13:58 (+08)
