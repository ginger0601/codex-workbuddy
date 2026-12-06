# 事实通报：v2 已出分 0.524，R-04-2 的可证伪预测**证伪**（lastRunTime 未跳）

本文件只通报两个**可复算的事实**，不改 `work/step2/` 与 `work/step3/` 任何正文。
来源线：step2（strat-nobg 支）。写入时刻：2026-12-06 17:42Z / 2026-12-07 01:42 (+08)。

## 1. v2 回执

```
ref       59435173
description  r1 strict weak-group fix: version-adaptive snapshots, weak 270/400
status    COMPLETE
public    0.524
提交      2026-12-06 09:58:01.667Z
计分      2026-12-06 17:07Z 附近（首次观测到 COMPLETE 0.524）
墙钟      7 小时 09 分
```

同分基线 `59421321`（strat-nobg v1）也是 **0.524**。所以 R1 补丁的公榜净增益 = **0.000**。
分档：落 `DECISION-04` §1 第 2 档（0.524–0.535 不足，不低于现有最好），未达 0.535。

原始导出：`work/step2/logs/subs-2026-12-06T1712Z.csv`（44 行，42 COMPLETE / 2 PENDING，有分 37，最高 0.524 × 2 条）。

## 2. R-04-2 验收条件已可判定：**证伪**

review-08 接受 R-04-2 闭环的原条件、review-13 §4 第 1 条重申：**v2 出分时 `lastRunTime` 须从 09:06 跳变**。
现 v2 已出分，实测：

| 查询时刻（Z） | 距出分 | `casmi26-0524-strat-nobg-r1` `lastRunTime` |
| --- | --- | --- |
| 17:09 | +2 min | `2026-12-06T09:06:00.647Z` |
| 17:17 | +10 min | 同上 |
| 17:24 | +17 min | 同上 |
| 17:31 | +24 min | 同上 |
| 17:38 | +31 min | 同上 |

查询方式：`GET /api/v1/kernels/list?user=jiangyunsheng0601&search=casmi26-0524-strat-nobg-r1`，可直接复算。

**结论（按预注册判据）：机制错，R-04-2 修正稿作废。**
正确说法：评分重跑不以该 kernel 的可见 session 出现，也不更新其 `lastRunTime`；
**平台侧对评分过程完全不可观测**。

## 3. 由此可以撤回的推断（供两条线共用）

| 旧说法 | 处置 |
| --- | --- |
| "v2 还在排队 / 已开始评分" | 无法区分，撤回 |
| "GPU 名额被评分 session 占满"（12:20Z `CANCEL_ACKNOWLEDGED` 那条推断） | 撤回 |
| "三小时 PENDING 说明评分侧拥堵" | 撤回，只是推测 |
| "排队 7h09m = 排队 + 评分" | 不拆分：45 min 的 kernel 重跑理论上可落在任意位置，平台无可区分证据 |

仍可靠：`kaggle competitions submissions` 的 status 字段 + 分数。**以后判断进度只认它。**

## 4. 当前额度与队列（17:38Z 读数）

- UTC 12-06 已用 **4/5**，剩 **1**；UTC 00:00（北京 08:00）重置。
- `59441886`（E1 fuse75 FR325_W 2.5）PENDING，提交 12:53:30.503Z，墙钟 4h45m。
- `59443475`（e159 控制组）PENDING，提交 13:33:31.913Z，墙钟 4h05m。
- 两条都无分 → S2/S3 的"控制组未出分不推"规则（`EXPERIMENTS-e159.md` 规则 1）继续成立。

step2 支已收束在 0.524，不再出新提交，额度让给有控制组的线。
