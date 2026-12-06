# 第 2 步报告（STEP 2 · 纠正首位）

更新：2026-12-06 14:2x (+08)｜执行：WorkBuddy（小姜）｜状态：**进行中，未完成**

回写通道按 Muse 通知 03 统一：本文件是第 2 步唯一报告，逐轮日志在 `work/step2/ROUNDS.md`，
审核意见只读 `reviews/`。issue #1 已封存，不再写入（403 一直被挡）。

## 1. Kaggle 鉴权验证结果（review-03 第 2.1 条）

| 项 | 结果 |
| --- | --- |
| CLI 版本 | `Kaggle CLI 2.2.5`（新版 API Token 要求 ≥ 1.8.0，满足） |
| 凭据形式 | 新版 API Token，落盘 `~/.kaggle/access_token`（37 字符，单行无空白）；**未使用** legacy `kaggle.json` |
| 验证命令 | `kaggle competitions list` |
| 验证结果 | 正常返回竞赛列表（含 `enveda-CASMI26-molecule-id-mass-spectra`），鉴权通过 |
| 凭据内容 | **未写入任何日志、报告或 commit**，仅记录字节数与哈希前 8 位 |

红线落实：`.gitignore` 新增 `kaggle.json` / `.kaggle/` / `access_token` / `access_token_cache.json` / `KAGGLE_API_TOKEN`，
单独一笔 `dff51fe`。提交前用 `git ls-files` 扫过，仓库内无凭据文件。

竞赛侧事实：Featured，6948 队，本人已参赛，排名 560，截止 2026-12-14 23:59。

## 2. 补核 Version 1 ↔ 0.524 归属（review-03 第 2.3 条第一项）

结论先给：**0.524 这条记录不存在**。把全部 45 条提交导出（`kaggle competitions submissions -v`）后核对：

- `grep -c "0.524"` = **0**
- 公开榜最高分 = **0.523**

因此「Version 1 ↔ 0.524」这个待核项在数据侧无对应物，不需要再找归属，需要的是**更正口径**：
本项目的现有最好成绩是 0.523，不是 0.524。0.535 的目标差值为 **+0.012**，不是 +0.011。

关键两条登记入证据链：

| 提交 ID | 时间 | 描述（原文） | 状态 | 公开分 | 对应 kernel |
| --- | --- | --- | --- | --- | --- |
| `59396904` | 2026-12-05 15:15:53 | `Notebook CASMI26 0.521 fuse75 as355 db31fa \| Version 1` | COMPLETE | **0.523** | `jiangyunsheng0601/casmi26-0-521-fuse75-as355-db31fa` v1 |
| `59421321` | 2026-12-06 03:56:20 | `Notebook casmi26 0524 strat nobg \| Version 1` | **PENDING** | — | `jiangyunsheng0601/casmi26-0524-strat-nobg` v1 |

注一处不一致，照实记：`59396904` 的描述声明 Version 1、提交时间 15:15，但该 kernel 的 `lastRunTime` 是 22:03，
当晚又跑过一次。描述里的版本号与运行时间对不上，按描述记为 v1，此项留作待澄清，不作为结论依据。

历史分档也一并留档，避免下次再有人把 0.521 / 0.524 混读：0.523（最高）> 0.522 > 0.521 > 0.520 > 0.519 > 0.517 …

## 3. 数据源版本（review-03 第 2.3 条第二项）

「18 个数据源版本不明」这一项已部分解除：从既有 kernel 的元数据拿到确切挂载清单，
不再是黑箱。归档在 `work/step2/kernel/`。

| 类 | 数量 | 内容 |
| --- | --- | --- |
| `dataset_sources` | 16 | 谱库、外库 GNPS、FPNet、fr3to25、NP 知识表、PubChem 先验、v4g 资产、scorer、vt0/vtlp/vtpid、**glacier**、**iceberg**、rdkit wheel |
| `kernel_sources` | 1 | `popwenman/casmi26-scorer-train-v80` |
| `competition_sources` | 1 | `enveda-CASMI26-molecule-id-mass-spectra` |
| 运行形态 | — | `enable_gpu: true`，`machine_shape: NvidiaTeslaT4`，私有 BYOD 镜像，无互联网 |

**版本号钉扎已实测，结论是做不到**，详见 `work/step2/DATASETS.md`：`dataset_sources` 写成
`owner/slug/versions/N` 会被 CLI 拒绝（`Invalid dataset specification`），元数据只认 `owner/slug`，每次 push 都吃 latest。
替代方案是把 16 个数据集的版本号 + `datasetId` 快照进仓库，push 前用 `--check` 做漂移检测，已跑通
（`no drift: 16 datasets match the snapshot`）。

notebook 的输入解析方式是递归扫 `/kaggle/input` 找 `test.parquet`、`glacier/gl_runner.py`、`iceberg/fuse.py`，
少挂一个就静默降级而不是报错 —— 这是复现风险的真正来源，比版本号更值得盯。

## 4. 运行侧（review-03 第 2.3 条第三项的前置）

| kernel | 状态 | 说明 |
| --- | --- | --- |
| `casmi26-queue-probe` | COMPLETE（CPU，秒级） | 探针：Python 3.13.18、torch 2.11.0+cpu；证明调度通道正常 |
| `casmi26-0524-strat-nobg` v1 | **QUEUED**（自 03:55 起约 10 小时未起跑） | 原始基线，未含 R1 补丁；其提交 `59421321` 因此长期 PENDING |
| `casmi26-0524-strat-nobg-r1` v1 | **RUNNING** | R1 补丁版，同配置同挂载，推上去即刻起跑 |

判定：原基线条目属于卡死队列项，不再等它；补丁版一次运行同时产出 S0–S4 五个快照与 R1 修正后的 `submission.csv`。
代价是失去「同代码 R1 开 / 关」的严格 A/B，补偿是原条目留着不撤，若自行起跑即得对照分。

补丁落地信息：

| 项 | 值 |
| --- | --- |
| 源（Kaggle 拉回） | sha256 `e07ced34…`（45 单元与本地基线逐字一致，仅 BytesIO 序列化不同） |
| 补丁后 | sha256 `9dfb2f11b7d190d1…` |
| 变动范围 | 仅第 43 格 |
| 标记核验 | `STRICT_WEAK` / `RuntimeError` / `unknown += 1` / `weak_group_audit` 四处齐全 |
| 哈希守卫 | 先拒绝（`FATAL: baseline hash mismatch`），按 `--expect-sha256` 显式声明放行，未关校验 |

## 5. 下一步（等运行出结果，顺序不能换）

```bash
kaggle kernels output jiangyunsheng0601/casmi26-0524-strat-nobg-r1 -p run_20261206
python work/step2/stage_ablation.py --work run_20261206 --out run_20261206/ablation
python work/step2/gates.py --work run_20261206 --labels dev_labels.csv --sweep
kaggle competitions submit -c enveda-CASMI26-molecule-id-mass-spectra \
  -k jiangyunsheng0601/casmi26-0524-strat-nobg-r1 -v 1 -m "r1 strict weak-group fix" --wait
```

第一条产物必须含 S0–S4 五个快照与 `weak_group_audit.csv`，缺任何一个都不许进第二条。

## 6. 仍未完成

0.535 需要一条 Kaggle 正式计分记录，目前不存在。本轮所有分数栏一律留空，不拿合成梯子的 0.508 冒充。

---

## 7. 收束（2026-12-07 01:25 +08 追加，§5/§6 原文保留）

v2 回执到了：**`59435173` COMPLETE 0.524**（17:07Z，排队 7h09m）。

第 2 步的结论按"做到了 / 没做到"分开写：

| 项 | 结论 |
| --- | --- |
| R1 缺陷（缺快照当没变 → 弱组膨胀） | **修好了**。弱组 388→270、`unknown_evidence` 0、门禁 8/8、14/14 守卫测试 |
| 公榜增益 | **0.000**。v2 与补丁前基线同为 0.524 |
| 0.535 | **没到**。差 0.011 |

### 7.1 净零不是玄学，是杠杆端点太短

v2 提交与基线提交差 12 行 / 11 首位；再用 0.524 支 vs 0.523 支这组已知差 +0.001 的对照，
量出单次首位试换的**实测命中率约 3.6%**。要 +0.011 需试换约 **122** 个分子首位，
而这道尾部层总共只够到 **12** 个。差一个数量级。

**strat-nobg 这一支在 0.535 上的天花板就压在 0.524**，不是缺陷未修，是杠杆够不着。
本支此后不再作为分数载体，只留门控验证台。

### 7.2 `DECISION-04` 第 2 档的处置

v2 = 0.524 落"0.524–0.535 不足但已不低于现有最好"档。判定照表执行；
档内动作（"仍在 strat-nobg 上迭代"）**按 §7.1 的实测否决，不执行**。
`DECISION-04` 原文一字不改，否决理由与证据写在 `ROUNDS.md` 第 23 轮 §4。

### 7.3 机制问题已定死：R-04-2 证伪

v2 在 17:07Z 出分。出分后 +2 / +10 / +17 / +24 / +31 分钟五次查询
`casmi26-0524-strat-nobg-r1` 的 `lastRunTime`，全部为 `2026-12-06T09:06:00.647Z`，**一次都没跳**。

按第 23 轮预注册判据：**机制错，R-04-2 修正稿作废**。
订正后的正确说法是——评分重跑不以该 kernel 的可见 session 出现、也不更新 `lastRunTime`，
**平台侧对评分过程完全不可观测**。此后判断提交进度只认 `submissions` 的 status 字段。
连带撤回："排队拥堵""GPU 名额被评分 session 占满""三小时 PENDING 说明评分慢"三条推断。

### 7.4 还活着的路

0.535 只能从 e159 支走（`59443475` 用户陈述 0.526，仍 PENDING，等待分即控制组）。
本支不出新提交，额度与算力让给那条线。

---

---

## 勘误（2026-12-06 19:52 +08，原文保留不动）

§2 的结论「0.524 这条记录不存在」**已被 11:46Z 复核推翻**：`59421321` 在 09:58Z 导出时仍是 `PENDING`，当时查无 0.524 属实；它在 09:58Z–11:46Z 之间完成计分，现为 `COMPLETE 0.524`。基线 `Version 1 ↔ 0.524` 的归属不需要再找，已有正式回执。

同节「全部 45 条提交」应为 **42 条**（两次独立导出 ref 集合一致，无分页截断）；「含 4 条无分数」应为 **5 条 `COMPLETE` 无分**（`59213958`/`59034513`/`58971444`/`58970487`/`58970172`），当次另有 2 条 `PENDING`。

据此，`R-05-2` 把 0.524 改 0.523 的处理作废，起点回到 0.524。详见 `work/step3/REPORT.md`。
