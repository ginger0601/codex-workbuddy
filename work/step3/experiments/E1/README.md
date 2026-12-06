# E1 · FR325_W 3.0 → 2.5（单常量消融）

对应 `work/step3/EXPERIMENTS-fuse75.md` 队列第 1 项。改一个常量，其余全不动。

## 推送件

| 项 | 值 |
| --- | --- |
| kernel | `jiangyunsheng0601/casmi26-fuse75-e1-fr325w-2-5` v1 |
| notebook | `casmi26-fuse75-e1-fr325w25.ipynb`（本目录，930,949 B） |
| SHA-256 | `633773f98cf879d0a6679990ca9f579c958cb1ac9a246cbaa3577c897880ff75` |
| 元数据 | `kernel-metadata.json`（`id` 已改为真实 slug，见下"坑"） |
| 父件 | `meta_0523/casmi26-0-521-fuse75-as355-db31fa.ipynb`（本地，`jiangyunsheng0601/casmi26-0-521-fuse75-as355-db31fa` v1） |

## 改动范围（可复算）

`E1-diff.txt` 是 cell 0 的 unified diff：**只改 1 行**。

```
-FR325_W = 3.0                 # Blend weight on within-list FRNet z-scores (key = -rank + W * z)
+FR325_W = 2.5                 # E1 ablation: 3.0 -> 2.5 (step3/EXPERIMENTS-fuse75.md)
```

逐单元比对：37 个单元里**只有 cell 0 不同**，其余 36 个逐字节相同。
配置常量 89 项，改动 1 项（`FR325_W`），其余 88 项与 `work/step2/reference_PARAMS-fuse75.txt` 逐项一致。

## 运行

| 项 | 值 |
| --- | --- |
| 起跑 | 2026-12-06 12:02:15Z |
| 完成 | 2026-12-06 12:48:38Z（46 分 23 秒） |
| 状态 | `KernelWorkerStatus.COMPLETE` |
| `candidate_audit.json` | `hidden_rerun: false`、`active_molecules: 12`、`output_rows: 400`、`runtime_seconds: 1112.8` |
| `submission_sha256` | `af9aec508539438eabd1922e05290a670e7dfa38dcfe09c27b732bbf290a037c` |
| 同轮基线 `submission_sha256` | 同上（**逐字节相同**） |

结论：**12 个可见分子上 `FR325_W` 没有动作**。这不是"平台区"的证明——smoke 跑只真排 12 个分子、其余 388 行是占位，本地产物在本支本来就分辨不出单开关差异。判读只能靠公榜。

## 提交

| 项 | 值 |
| --- | --- |
| ref | `59441886` |
| 记录时刻 | 2026-12-06 12:53:30Z（CLI 返回于 12:56Z 前后） |
| 描述 | `E1 FR325_W 3.0->2.5 \| base fuse75 0.523 \| single knob` |
| 状态（12:53Z 导出） | `PENDING` |

## 坑

`kaggle kernels push` 会按 `title` 重新 slug 化生成实际 id。我原填 `…fr325w25`，标题 slug 是 `…fr325w-2-5`，kernel 建在后者下，用原 id 查 status 直接 403。
已把 `kernel-metadata.json` 的 `id` 改成真实 slug，否则下一次 push 会再建一个新库。
