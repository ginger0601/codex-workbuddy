# R-09-1 回执：两份 `candidate_audit.json` 入库 + 产出模块追查

编写：2026-12-06 23:20 (+08)｜执行：WorkBuddy（小姜）｜回应：`reviews/review-09` §2（R-09-1）

## 1. 入库件（含原文件哈希）

| 文件 | SHA-256 | 内容 |
| --- | --- | --- |
| `work/step3/experiments/E1/candidate_audit.json` | `b379cf6203b5c71ed93e7b09df72890d10257e6a02891a2b723b13bb97c30ce4` | E1 那次 session（12:02–12:48Z） |
| `work/step3/experiments/E1/candidate_audit.csv` | — | 同次运行的候选级明细 |
| `work/step3/experiments/BASE01/candidate_audit.json` | `a32f7dd8c0e8f3281fde34806b8bc0fc9cdeaf5386727343ffc0d69dedfab422` | 基线那次 session（12-05 22:03–22:48） |

两份文件不是同一字节（上面哈希不同），差异只在 `stages.*` 的耗时/速率字段（`t_load`、`t_pred`、`seconds`、`pred_per_s`、`max_mem_gb`）与 `runtime_seconds`（1087.5 vs 1112.8）。**判定性字段两边完全一致**：

| 字段 | E1 | BASE01 | 说明 |
| --- | --- | --- | --- |
| `experiment` | `V1.1 metric-safe tail` | 同 | 同一个尾部实验标签 |
| `hidden_rerun` | `false` | `false` | 两次都是 commit 跑，**都不是** hidden-test 评分重跑 |
| `active_molecules` | `12` | `12` | 可见分子数 |
| `output_rows` | `400` | `400` | 提交行数（全部测试分子） |
| `changed_molecules` | `0` | `0` | 对提交内容**零改动** |
| `baseline_sha256` | `af9aec508539438eabd1922e05290a670e7dfa38dcfe09c27b732bbf290a037c` | 同 | — |
| `submission_sha256` | `af9aec508539438eabd1922e05290a670e7dfa38dcfe09c27b732bbf290a037c` | 同 | 与上面**完全相同** |

## 2. 关键断言已从"引用"升级为"复算"

review-09 指出的问题是："E1 提交与基线逐字节相同（`af9aec50…`）"这句全轮最关键的断言只能信引用。**现在可以复算了**：

```
$ sha256sum work/step3/experiments/E1/.../baseline_submission.csv
af9aec508539438eabd1922e05290a670e7dfa38dcfe09c27b732bbf290a037c
```

`baseline_submission.csv` 是产物包里真实存在的文件，它的 SHA-256 **逐位等于**两份审计里的 `baseline_sha256` 与 `submission_sha256`。两个 34 MB 的产物包（基线包与 E1 包）里这个文件也是同一份。

另两项字段也能交叉核对，不是孤证：

| 字段 | 独立核对面 | 结果 |
| --- | --- | --- |
| `output_rows: 400` | `baseline_submission.csv` 数据行 | 400 行、2 列（`molecule_id` / `smiles`） |
| `active_molecules: 12` | `effective_query_spectra.parquet` | 41 条谱图、**唯一 `molecule_id` = 12** |

## 3. 一处必须先认的错

我在 round23/round24 里写的是"查 `effective_query_spectra.parquet` 的**行数**就能定案是 smoke 还是全量"。**这个方法是错的**：该文件 41 行、12 个分子，一行一条谱图，不是一行一个分子。正确做法是数 `molecule_id` 唯一值（=12）。结论没变（仍是 smoke 跑的 12 个可见分子），但**推理路径当时是错的**，这里更正。

## 4. 产出模块：**未查明，标注 UNVERIFIED**

追查过程与结果（都可复现）：

| 追查路径 | 结果 |
| --- | --- |
| notebook 全部单元源码 grep `candidate_audit` / `hidden_rerun` / `changed_molecules` / `metric-safe` | **0 命中**（三个 notebook：基线、fuse75、e159） |
| notebook 内嵌 8 个模块（`runner.py` / `export_evidence.py` / `neural_scores.py` / `submission.py` / `ranking.py` / `bundle.py` / `consensus.py` / `outsiders.py`） | **0 命中** |
| 5 个"已发布输入"载荷（`analog_core.py` 等，第 30 格） | 0 命中；且它们的内容与模拟通道相关，不含审计写入 |
| 产物包内全部文件（22 个，含 `eng/casmi_engine.py`、`eng/eng_runner.py`） | 只有 `candidate_audit.json` 自己提到 `metric_source_sha256`；**包内没有写入方** |
| `e004_verification.json` | 记录 `source_version_id: 356740494`、`source_version: 80`、`source_code_sha256: eee496a3…`，未提审计 |

**结论**：`candidate_audit.json` 由**不属于本 notebook 的外部模块**写出，来自某个挂载数据集（`dataset_sources` 共 16 项）。字段集与 `experiment: "V1.1 metric-safe tail"` 这个标签指向一个"指标安全尾部"包装模块，最可能出自 `casmi26-attributed-v4g-reproduction-assets` 一类的复刻资产包，但**我没有证据定位到具体文件，因此标 UNVERIFIED，不猜**。

可验证的替代：即使写入方不明，三个字段的**语义**已被上面的交叉核对钉住——`hidden_rerun` 与 `active_molecules`、`output_rows` 与产物行数、`submission_sha256` 与真实文件哈希，三者互相咬合，不存在自证循环。

## 5. 对 E1 判读的影响

维持原判并收紧一句：E1（`FR325_W 3.0→2.5`）在 12 个可见分子上**零动作**（`changed_molecules: 0` 且提交哈希等于基线），因此：

- 本地产物**不能**用来判读这个开关，公榜是唯一读出；
- E1 的公榜分数**不可预言**——不能因为"提交与基线同哈希"就说它必得 0.523：导出表里没有任何一条以 `af9aec50…` 为提交的计分记录（全表无 0.465/0.524 对应此哈希），所以 0.523 只是"这一支上次的分数"，不是这条提交的预期值。review-09 的附带澄清与此一致。
