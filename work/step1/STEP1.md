# 第 1 步 · 基线冻结与验证口径

**结论：基线文件身份 PASS，代码完整性 PASS，分组回退逻辑与 PLAN 描述一致；但 Kaggle 版本/提交 ID 归属、数据挂载版本、逐分子运行产物三项因本机无凭据、无数据、无 GPU 同类算力，全部停在 UNVERIFIED，证据等级只到"代码静态层"，尚不足以支撑任何提分结论。**

- 基线：`casmi26-0524-strat-nobg.ipynb`
- SHA-256：`80965df59efccd032ba845805ce327e95fe2546d8c2c207c65afaf7ba2548e38`（与任务书声明一致）
- 本地冻结目录：`D:\WorkBuddy\Claw\casmi26-0535\step1\`
- 原件未改动：`D:\Users\lenovo\Downloads\casmi26-0524-strat-nobg.ipynb`（923,888 bytes，mtime 2026-12-06 12:39）

## 1. 文件身份

| 核对项 | 期望 | 实际 | 判定 |
|---|---|---|---|
| SHA-256 | `80965df5…2548e38` | `80965df5…2548e38` | PASS |
| 字节数 | — | 923,888 | 记录 |
| 单元总数 | 45 | 45 | PASS |
| 代码单元 | 40 | 40 | PASS |
| 说明单元 | — | 5 | 记录 |
| nbformat | — | 4.4 | 记录 |
| 声明内核 | — | Python 3.13.16 | 记录 |
| 备份副本哈希 | 同原件 | 同原件 | PASS |

## 2. 配置冻结

配置格为第 3 格（1-based），模块级常量 **89 个**，全量登记在 `baseline_identity.json` → `config_constants`。

关键项：

| 开关 | 值 | 说明 |
|---|---|---|
| `VARIANT` / `CUSTOM` | `CUSTOM` / `w_top=0.25, w_mid=0.75, rescue=0` | rank1 神经权重 0.25，rank2–25 权重 0.75 |
| `PHYSICAL` / `PROVENANCE` | `True` / `False` | 碎片物理校验开，溯源重排关 |
| `FRAG_ON_V2` | `True` | 碎片校验读 `submission_V2.csv`（变体 M） |
| `ENABLE_K14_DEDUP` | `True` | InChIKey-14 去重后回填 |
| `V8`→`MASS_ON`/`RR8` | `MASS` → `True`/`False` | timsTOF 质量先验开，RR8 异构重排关 |
| `EXTLIB_TAU` / `EXTLIB_TIER2_TAU` | `0.80` / `None` | Tier-2 hedge 关闭 |
| `EXTLIB_NIST_CLEAN` | `True` | 有外库来源时剔除 NIST 派生行 |
| `ENABLE_EXTLIB2` / `EXTLIB_CROSS_ADDUCT` | `False` / `False` | 外库 Source C 未开，严格 v14 precursor_mz |
| `ENABLE_N1C` / `ENABLE_N1C_DL1` | `True` / `True` | N-1c 与外库 D-L1 均启用 |
| `ENABLE_APRIOR` / `ENABLE_UNIQ` / `ENABLE_NPX` / `ENABLE_E180X` | ~~全 `False`~~ **实为全 `True`** | ~~四个可选重排器本版均关~~ **见下方勘误：四个重排器本版全开** |
| `TIME_GUARD_HOURS` | `7.5` | 总时间守卫 |

各模块 session 上限：`N1C_DL1 8.2h`、`FR325 8.2h`、`P5_TAIL 8.0h`、`APRIOR 8.65h`、`NPX 8.72h`、`UNIQ 8.75h`、`E180X 8.80h`，对应 Kaggle 9h 硬上限的分段退让。

## 3. 代码完整性（本步最硬的证据）

基线用两种压缩方式装代码，两种都自带声明的 SHA-256。我独立重算，全部自洽：

| 校验对象 | 数量 | 通过 | 说明 |
|---|---|---|---|
| `stored losslessly` 代码块 | 21 | 21 | 逐块解压后重算 SHA-256 = 单元内 `assert` 声明值；最大一块解压 529,460 B（主流程） |
| 已发布输入载荷（第 33 格） | 5 | 5 | `analog_core.py` 11,166 B、`analog_fpnet.py` 3,771 B、`analog_gen.py` 12,113 B、`frag_rescore.py` 12,857 B、`analog_ranker3.txt` 1,057,693 B |

合计 26/26 全中。含义：**这份文件的代码与它自己声明的代码是同一份**，没有被外部改过。解码后的可读源码落在 `decoded/`（21 个 `.py`）与 `published_inputs/`（5 个文件），后续消融不必对着二进制猜。

## 4. 分组回退逻辑核对（PLAN 第 43 / 45 格）

| 环节 | 实际位置 | 内容 | 判定 |
|---|---|---|---|
| 快照 | 第 38 格 | 写 `submission_pre_overlay.csv`，供末格读取 | 一致 |
| 弱组判定 | 第 43 格 | `_weak_group(work, lib_tau=0.825)`：`library_max < 0.825` + 外库阶段未动首位 + 全正离子谱 | 一致 |
| 分组回退 | 第 45 格 | `STRAT_ON=True`、`STRAT_GROUP='weak'`、`STRAT_SNAPSHOT='submission_pre_overlay.csv'`，全篇最后执行 | 一致 |
| 失败模式 | 第 45 格 | 异常捕获 → 保留原 `submission.csv`；仅非 rerun 才 raise | 安全 |
| 写出顺序 | 第 45 格 | 先写 `submission_pre_strat.csv`，再 tmp + `os.replace` 原子替换 | 安全 |
| 行/列断言 | 第 45 格 | 行数不变、`molecule_id` 顺序不变、每行 1–25 个非空 SMILES | 有 |

## 5. 两个必须在一审前说清的风险

**R1 · 弱组判定在缺文件时会"默认为真"。**
第 43 格用 `rd = lambda p: dict(...) if os.path.exists(p) else {}` 读三个快照。若 `submission_pre_apex_extlib.csv`、`submission_pre_uniq.csv`、`submission_before_vt.csv` 任一缺失，`pr` 与 `cur` 都退化为空，`r1(pr.get(m, x0)) == r1(cur.get(m, x0))` 恒真，弱组随即放大成"全部低库谱 + 正离子"分子，末格会把一大批分子拉回旧快照。目前看不到显式存在性断言。建议第 2 步动手前补一条"三个快照必须存在且行数等于 submission"的前置检查，否则改动的 ΔRR 无法归因。

**R2 · 依赖无钉扎、压缩代码占大头。**
全篇没有 `pip install`，也没有任何 `==` 版本号；RDKit 被引用 9 处但不锁版本，只靠 Kaggle 镜像现状。45 格里 21 格是压缩代码（含 529KB 主流程）。同一份 notebook 在不同镜像上重跑，分数差异无法与改动分离——这正是"分数与交付版本无法对应"的典型来源。建议正式计分前登记镜像与 `rdkit.__version__` 实测值。

## 6. 证据分级（按本项目口径，低→高）

| 级别 | 状态 | 本步产出 |
|---|---|---|
| 文件/代码静态核实 | **已做** | 哈希、单元、26/26 内嵌块、89 配置常量、末格逻辑 |
| 本地回放 | **不可能** | 本机无 18 个数据源（仅回收站残留样例）、无 RDKit、RTX 5060 Laptop 8GB／32 核，与 Kaggle 目标机型不同 |
| 可见集预演日志 | **无** | 无 Kaggle 凭据，无法跑 commit |
| 本地代理面板 | **无** | 需可见集真值与各阶段中间产物，依赖上一次运行 |
| 公开榜 | **无** | 无提交 ID、无版本号、无分数页面 |

**因此：0.524 的归属（Version 1 ↔ 公开榜）本步无法确认，标记 UNVERIFIED。** 基线首格自述"Version 1 上交了这份提交，本版只加文字、代码单元完全相同"，这是作者声明，不是计分证据。任务书要求的"核对 Version 1 与正式计分记录"必须拿到 Kaggle 账号侧证据才能闭环。

## 7. 逐分子产物：为什么本步交不出来

任务书第 1 步要求"用同一套输入保存每分子的分组、各阶段候选、模型分数、最终排序和耗时"。这需要真跑一遍全链路（Kaggle 9h 级）。本机缺数据、缺依赖、算力不同，任何本地重跑都不能代表线上结果，按项目口径不许当证据。故本步不产出逐分子表，也不编造 Top-1 / Recall@25 / MRR@25 数值。

## 8. 阻塞项与所需材料

| 阻塞 | 影响 | 需要 |
|---|---|---|
| 无 `kaggle.json`（`~/.kaggle` 为空） | 无法登记提交 ID / 版本 / 公榜分数，无法跑 commit | 用户提供 API token 或授权 |
| 18 个数据源无版本清单 | 数据挂载版本无法登记 | Kaggle Data 页版本号，或授权我读取 |
| 无正式计分额度授权 | 第 4 步无法实榜计分 | 用户明确授权提交 |

## 9. 下一步（第 2 步准备）

已把三个末段重排器的开关矩阵扫出来（`ablation_switch_matrix.json`）：

| 阶段 | 实现格（1-based） | 可动开关 |
|---|---|---|
| 分子式共识 overlay | 39 | `LIB_HIT_GATE=0.78`、`PIN_OLD_LEADER=True`、`POP_W/SPEC_W/NP_W=0.12` |
| AN2 模拟通道插第 2 位 | 40 | 无独立开关，随 `_strat` 分组回退整体生效/失效 |
| ICE+GL 异构融合 v2 | 41 | `PHYSICAL`、`PHYSICAL_POST_SECONDS=1500` |
| STRAT 分组回退 | 45 | `STRAT_ON`、`STRAT_GROUP`、`STRAT_SNAPSHOT` |

第 2 步第一件事：先修 R1（快照存在性断言），再做"固定候选池 + 弱组/非弱组分开"的单因素消融。没有 Kaggle 权限前，我能推进的是开关矩阵与消融脚本的静态可执行化；一旦拿到权限，按 `基线 → 单开关 → 组合` 顺序跑。

## 10. 产物清单

| 文件 | 内容 |
|---|---|
| `baseline/casmi26-0524-strat-nobg.ipynb` | 原件只读副本（哈希同原件） |
| `baseline_identity.json` | 身份、89 配置常量、守卫、时间预算、本地环境 |
| `cell_map.csv` | 45 格逐格角色（0/1-based 双标号） |
| `config_lock.md` | 配置锁人读版 |
| `decoded_blobs_verify.json` + `decoded/` | 21 个压缩块校验与解码源码 |
| `published_inputs_verify.json` + `published_inputs/` | 5 个已发布输入校验与还原 |
| `ablation_switch_matrix.json` | 89 开关 × 消费单元映射 |
| `SHA256SUMS.txt` | 上述全部产物哈希 |

---

*记录人：WorkBuddy（小姜）｜2026-12-06 13:12 (+08)｜证据等级：代码静态层*

---

## 勘误（2026-12-06 23:30 +08，原文保留删除线，不抹掉）

**第 2 节配置表曾写"四个可选重排器 APRIOR / UNIQ / NPX / E180X 本版均关"，这是读错了。**

- 那四行 `ENABLE_* = False` 位于 `if V28_PARITY_ROLLBACK:` 与 `if V29_PARITY_ROLLBACK:` 两个条件块**内部**，只在回滚开关打开时生效；
- 两个回滚开关的实际取值都是 `False`（`V28_PARITY_ROLLBACK = False`、`V29_PARITY_ROLLBACK = False`），因此四个重排器**全部处于开启状态**。

**影响**：不影响第 1 步任何身份结论（哈希、单元数、代码完整性 26/26、分组回退），只影响"本版哪些尾部开关是开的"这一描述。真实的第 1 步配置应是：N1C / N1C-DL1 / Dual-Mode Mass Sync / P5 Tail / FR3-25 / APRIOR / UNIQ / NPX / E180X **全开**，`EXTLIB_TIER2_TAU=0.72`（非 None），`V8='MASS'`。

**发现路径**：第 25 轮做 0.526 参考代码 diff 时，把两版配置格逐常量比对，89 项零差异，与"基线全关"的旧描述直接冲突；回到基线原文核对，确认旧描述错在没看条件块缩进。
