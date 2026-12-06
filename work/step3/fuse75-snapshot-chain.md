# fuse75-as355 的快照链（为第 3 步门禁适配做准备）

来源：`meta_0523/casmi26-0-521-fuse75-as355-db31fa.ipynb` 全文扫描写盘调用，
按 cell 顺序排列。只记事实，不作推断。

| 顺序 | 文件 | 写它的 cell | 含义 |
| --- | --- | --- | --- |
| 0 | `submission_baseline0465.csv` | 9 | 上游 0.465 基线 |
| 1 | `submission_V2.csv` | 9 | V2 变体（上游默认） |
| — | `submission_control_V2.csv` | 9 / 11 | 控制臂 |
| — | `submission_physical0472_control.csv` | 11 | physical 开关的对照 |
| 2 | `submission_pre_dualsync.csv` | 15 | dual-mode mass sync 之前 |
| 3 | `submission_pre_n1c.csv` | 24 | N1c 网络重排之前 |
| 4 | `submission_pre_n1c_dl1.csv` | 24 | D-L1 之前 |
| 5 | `submission_pre_apex_extlib.csv` | 24 | 外库 overlay 之前 |
| 6 | `submission_pre_p5tail.csv` | 24 | P5 tail 之前 |
| 7 | `submission_pre_fr325.csv` | 24 | FR 3-25 之前 |
| 8 | `submission_pre_aprior.csv` | 24 | APRIOR 之前 |
| 9 | `submission_pre_npx.csv` | 24 | NPX 之前 |
| 10 | `submission_pre_e180x.csv` | 24 | E180X 之前 |
| 11 | `submission_pre_uniq.csv` | 24 | UNIQ 之前 |
| 12 | `submission_pre_support.csv` | 31 | support 之前 |
| 13 | `submission_before_vt.csv` | 33 | VT overlay 之前 |
| 14 | `submission_before_agree.csv` | 33 | agree 之前 |
| 15 | `submission_pre_icegl2.csv` | 35 | ICEBERG/GLACIER 2 之前 |
| 16 | `submission_before_fclc.csv` | 36 | FCLC 之前 |
| 17 | `submission.csv` | 36 之后 | 最终 |

## 与 strat-nobg 的三处差别（门禁不能直接套用）

1. **层级多得多**：strat-nobg 是 5 级，这里是 18 级。`verify_run.py` 的 `LADDER` 写死了名字，
   直接拿来跑会全条 FAIL —— 不是产物有问题，是校验器不认识这条件。
2. **`pre_` 的语义相反**：strat-nobg 里 `submission_pre_overlay` 是最晚的一级（overlay 是最后一步）；
   这里 `submission_pre_uniq` 明确是"UNIQ 阶段之前"，也就是较早的一级。同一个前缀两支含义不同，
   第 15 轮踩过的那个坑在这里换个方向又会出现一次。
3. **本支有 `submission_pre_uniq.csv`**，而 strat-nobg 那份从来不写它（v1 就是死在按名字找它）。

所以第 3 步要用的是**新的 LADDER + 新的必需项集合**，不是改几个字符串。
在 E1 开跑之前必须先把它定下来，否则产物没法过门禁。

## 尚未确认

- 这条链里哪些是"每次运行必写"、哪些是"预算不够就跳过"（配置里每个阶段都有 `*_BUDGET_S`，
  跳过时快照还写不写，日志里没直接证据）；
- `run_fr325_after_p5` 为 True，说明 P5 与 FR325 的执行顺序与文件名的字面顺序相反，
  与第 15 轮"pre 不等于更早"是同一类问题，需要在真实产物上按首位变动重新验一遍，不能按名字排。

这两条等真实产物到手再定，不猜。
