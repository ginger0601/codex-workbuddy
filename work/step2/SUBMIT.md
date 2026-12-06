# 提交流程（第 4 步入口，先写死再执行）

这份文件的存在意义：提交是有额度的、不可撤回的动作，所以**判定规则必须先写死**，
不能等看到分数再解释。今天（2026-12-06）已用掉 1 次，那条 `PENDING`（ref 59421321，03:56）
属于已判死的 QUEUED 基线，大概率永远不会结算。

## 1. 提交前的硬门禁（一条不过就不许提交）

```bash
python work/step2/verify_run.py --work <下载目录>
```

必须 `hard checks` 全过。特别是：

- `C7 audit csv` —— `weak_group_audit.csv` 存在且 `diag.weak` 与表内 `is_weak==1` 的行数一致；
- `C8` —— `diag.snapshots_missing == []`；
- `C1` —— 必需快照 4/4。

上一次（v1）就是 C7/C8 直接 FAIL，因为它连审计表都没写出来。门禁挡住了。

## 2. 提交命令（要用 notebook 版本，不要用本地文件）

```bash
kaggle competitions submit -c enveda-CASMI26-molecule-id-mass-spectra \
  -k jiangyunsheng0601/casmi26-0524-strat-nobg-r1 -v 2 \
  -m "r1 weak-group guard + strat" --wait
```

用 `-k/-v` 而不是 `-f submission.csv` 的理由：命令行本地文件提交等于**第二次**上传，
与 notebook 版本可能不是同一份字节；用 kernel 版本能保证"分数对应的就是那次运行的产物"。

## 3. 提交后必须记录的五件事（缺一项这次提交就算白花）

| 项 | 从哪儿拿 |
| --- | --- |
| submission ref | `kaggle competitions submissions -c ...` 第一行 |
| kernel 版本号 | 提交命令里的 `-v`，以及 `kaggle kernels status` |
| public score | 同上表 `publicScore` |
| 与该版本对应的补丁哈希 | `work/step2/logs/r1_patch_meta.json` |
| 快照清单哈希 | `sha256sum` 四个必需快照，记进 `ROUNDS.md` |

## 4. 分数解读的预注册规则（先写，防止事后编故事）

- **≥ 0.535**：达标线达成，进入双审流程，把分数、ref、版本、哈希一起交。
- **0.523 ≤ s < 0.535**：未达标。先确认 R1 修正的实际作用范围（`diag.weak` 从多少变到多少），
  再判断是"策略方向对但幅度不够"还是"根本没生效"，二者对应完全不同的下一步。
- **s < 0.523**：视为回退。立刻停手，不再在同一方向上连提交，回到 `GATE_MATRIX.md` 的
  判死规则，转第 3 步候选补漏。

基线口径：公开榜最高 **0.523**（ref 59396904）。所谓"0.524"在提交记录里 **0 次出现**，
所以本轮的比较基准是 0.523，距 0.535 差 **+0.012**。

（下界原写 0.524，一审 R-05-2 指出 `[0.523, 0.524)` 会落进带外无定义，已改为 0.523。
`0.5235` 这类值按"高于现有最好但未达标"处理，落在中间带。）

## 5. 额度纪律

- 每天先查 `kaggle competitions submissions`，用掉几次心里要有数；
- 一次提交对应一个明确假设，不做"试试看"式连提；
- 失败（ERROR / PENDING 卡死）不占分数的提交要单独记账，别和有效尝试混在一起。
