# 数据源版本锁定记录（第 2 步）

时间：2026-12-06 14:2x (+08)｜状态：**已记录，无法在元数据中钉扎**

## 1. 结论先说：版本号钉不死

Muse 通知 03 要求"钉扎 18 个数据源版本"。实测下来，**这件事在工具层面做不到**，不是没做，是做不了。

kernel 元数据的 `dataset_sources` 只接受 `owner/slug` 两段。写成 `owner/slug/versions/N` 会被 CLI 直接拒绝：

```
$ kaggle kernels push          # dataset_sources = ["metric/rdkit-2026-3-3-wheel/versions/1"]
Invalid dataset specification metric/rdkit-2026-3-3-wheel/versions/1
```

推的是一个 CPU 微型 kernel，几十秒就返回，专门用来验这条语法，没有占用 GPU 队列。
结论：Kaggle CLI 2.2.5 的 kernel 元数据不支持带版本的 dataset spec，每次 push 用的都是该数据集的 **latest**。

`kernel_sources`（`popwenman/casmi26-scorer-train-v80`）同理，元数据里没有版本字段。

## 2. 替代方案：快照 + 漂移检查

既然钉不住，就改成两步走，保证"用了新数据"这件事至少不会静默发生：

1. **push 前记录快照** —— `python fetch_dsver.py` 把 16 个数据集的当前版本号、更新时间和不可变的 `datasetId` 写进 `dataset_versions.json`，跟着 commit 一起冻结；
2. **push 前做漂移检查** —— `python fetch_dsver.py --check` 与快照比对，任何版本变化返回码 1 并列出明细。

`datasetId` 是关键锚点：即使 slug 被改名，id 不会变。当前快照与线上一致，`--check` 返回 `no drift: 16 datasets match the snapshot`。

## 3. 当前快照

| 数据集 | 版本 | 更新日 | datasetId |
| --- | --- | --- | --- |
| `samartalwar/casmi-2026-spectral-library-massbankharmonized` | v1 | 2026-09-17 | 12067949 |
| `sanpier/casmi-spectrum-model-v1` | v1 | 2026-10-23 | 12807110 |
| `taeyangg4/casmi26-extlib-gnps-full` | v1 | 2026-11-09 | 13212649 |
| `dmitriigluzdov/casmi26-fold-safe-fpnet` | v5 | 2026-10-21 | 12294307 |
| `taeyangg4/casmi26-fr3to25-clean` | v1 | 2026-11-14 | 13341221 |
| `dmitriigluzdov/casmi26-natural-product-knowledge-table` | v10 | 2026-10-23 | 12286675 |
| `dmitriigluzdov/casmi26-natural-product-panel-benchmark` | v10 | 2026-10-20 | 12288074 |
| `dmitriigluzdov/casmi26-pubchem-popularity-prior` | v13 | 2026-10-27 | 12284543 |
| `dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets` | v9 | 2026-10-28 | 12249083 |
| `ishankarnick/casmi-scorer-x1full` | v1 | 2026-11-08 | 13181051 |
| `ishankarnick/casmi26-vt0` | v1 | 2026-11-10 | 13224901 |
| `ishankarnick/casmi26-vtlp` | v2 | 2026-11-10 | 13229779 |
| `ishankarnick/casmi26-vtpid` | v1 | 2026-11-27 | 13729463 |
| `ahmedberatozer/casmi26-glacier` | v1 | 2026-09-28 | 12248560 |
| `ahmedberatozer/casmi26-iceberg` | v1 | 2026-09-26 | 12205763 |
| `metric/rdkit-2026-3-3-wheel` | v1 | 2026-09-08 | 11951175 |

外加 `kernel_sources: popwenman/casmi26-scorer-train-v80`（不可钉版本）与竞赛数据 `enveda-CASMI26-molecule-id-mass-spectra`（官方提供，不受此次锁影响）。

## 4. 对复现性的真实影响

必须说清楚：**这条通道上的复现差异永远无法与代码改动彻底分离**。任何一次 push 用的都是当时 latest，若某个数据集在我们两次运行之间更新，分数差异就掺了数据变量。

能做的是把变量缩小到可观测：
- 快照进仓库，谁都能查"那次跑用的是哪一版"；
- `--check` 在 push 前拦住变化并报警；
- 若真的发生漂移，当次结果标 `data_drift`，不作为对照依据。

这比"18 个版本不明"强，但比真正锁死弱。这个差距写在这里，不往下藏。

## 5. 另一个更值得盯的风险

notebook 的输入是靠**递归扫 `/kaggle/input`** 找文件的（`test.parquet`、`glacier/gl_runner.py`、`iceberg/fuse.py`）。
挂载集合少一个，它不会报错，而是静默走到降级分支。所以比版本号更致命的是**挂载清单是否完整** ——
清单已归档在 `work/step2/kernel/`，每次 push 前应与原件 diff 一次。
