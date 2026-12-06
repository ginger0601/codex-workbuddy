# 基线配置锁（casmi26-0524-strat-nobg.ipynb · 第 3 格）

- 文件 SHA-256：`80965df59efccd032ba845805ce327e95fe2546d8c2c207c65afaf7ba2548e38`（与任务书声明一致：PASS）
- 配置常量：89 个，全量登记于 `baseline_identity.json` 的 `config_constants`
- 时间守卫：`TIME_GUARD_HOURS = 7.5`；各模块 session 上限见下表

## 生效开关（按模块分组）

| 开关 | 值 | 含义 |
|---|---|---|
| `V28_PARITY_ROLLBACK` | `False` |  |
| `V29_PARITY_ROLLBACK` | `False` |  |
| `VARIANT` | `'CUSTOM'` | CUSTOM：rank1 神经权重 0.25，rank2-25 权重 0.75 |
| `CUSTOM` | `dict(w_top=0.25, w_mid=0.75, rescue=0)` | w_top=0.25 / w_mid=0.75 / rescue=0 |
| `RRF_OFFSET` | `3.0` |  |
| `COMMIT_MODE` | `'smoke'` |  |
| `OUTSIDERS_PER_MOLECULE` | `20` |  |
| `TIME_GUARD_HOURS` | `7.5` |  |
| `QUIET_LOGS` | `True` |  |
| `ENABLE_TAIL_SLOT` | `True` |  |
| `PHYSICAL_POST_SECONDS` | `1500` |  |
| `SEED_DATASET` | `'casmi26-self-trained-scorer-seeds'` |  |
| `PHYSICAL` | `True` | 碎片物理校验开 |
| `PROVENANCE` | `False` | 溯源重排关 |
| `FRAG_ON_V2` | `True` | 变体 M：碎片校验读 submission_V2.csv |
| `ENABLE_K14_DEDUP` | `True` | InChIKey-14 去重并回填 |
| `LIB_HIT_GATE` | `0.78` |  |
| `NP_PROMO_MARGIN` | `None` |  |
| `PIN_OLD_LEADER` | `True` |  |
| `OUTSIDER_FILL` | `True` |  |
| `MASS_ON` | `V8 in ('MASS', 'BOTH')` |  |
| `RR8` | `V8 in ('RR', 'BOTH')` |  |
| `EXTLIB_TAU` | `0.80` |  |
| `EXTLIB_TIER2_TAU` | `None` | None → Tier-2 hedge 关闭 |
| `EXTLIB_NIST_CLEAN` | `True` |  |
| `EXTLIB_LIB_TAU` | `0.90` |  |
| `EXTLIB_K` | `4` |  |
| `EXTLIB_MAX_PPM` | `15.0` |  |
| `ENABLE_EXTLIB2` | `False` | 消融闸：Source C 未开 |
| `EXTLIB_CROSS_ADDUCT` | `False` | 严格 v14 precursor_mz 匹配 |
| `ENABLE_DUAL_MODE_MASS_SYNC` | `True` |  |
| `DUAL_MODE_MAX_PPM` | `3.0` |  |
| `ENABLE_N1C` | `True` |  |
| `N1C_LAM` | `0.35` |  |
| `N1C_TAU` | `0.60` |  |
| `N1C_LIB_SHIELD` | `0.90` |  |
| `ENABLE_N1C_DL1` | `True` |  |
| `N1C_DL1_LAM` | `0.35` |  |
| `N1C_DL1_LIB_K` | `5` |  |
| `N1C_DL1_BUDGET_S` | `1800.0` |  |
| `N1C_DL1_SESSION_S` | `8.2 * 3600` |  |
| `RUN_FR325_AFTER_P5` | `False` |  |
| `ENABLE_P5_TAIL` | `True` |  |
| `P5_TAIL_BUDGET_S` | `5400.0` |  |
| `P5_TAIL_SESSION_S` | `8.6 * 3600` |  |
| `ENABLE_FR325` | `True` |  |
| `FR325_W` | `3.0` |  |
| `FR325_BUDGET_S` | `2400.0` |  |
| `FR325_SESSION_S` | `8.4 * 3600` |  |
| `ENABLE_APRIOR` | `False` |  |
| `APRIOR_LAM` | `0.5` |  |
| `APRIOR_GAMMA` | `1.5` |  |
| `APRIOR_KEEP1` | `True` |  |
| `APRIOR_PROTECT` | `True` |  |
| `APRIOR_PROTECT_LIB` | `0.90` |  |
| `APRIOR_N_TRAIN` | `60000` |  |
| `APRIOR_TREES` | `300` |  |
| `APRIOR_BUDGET_S` | `1500.0` |  |
| `APRIOR_SESSION_S` | `8.65 * 3600` |  |
| `ENABLE_UNIQ` | `False` |  |
| `UNIQ_TAU_OWN` | `0.60` |  |
| `UNIQ_DELTA` | `0.05` |  |
| `UNIQ_SINK` | `True` |  |
| `UNIQ_TAU_SINK` | `0.85` |  |
| `UNIQ_DELTA_SINK` | `0.10` |  |
| `UNIQ_MIN_MATCH` | `4` |  |
| `UNIQ_MAX_REFS` | `48` |  |
| `UNIQ_ROUNDS` | `3` |  |
| `UNIQ_FP` | `True` |  |
| `UNIQ_DELTA_FP` | `0.0` |  |
| `UNIQ_FP_TOP` | `3` |  |
| `UNIQ_BUDGET_S` | `1800.0` |  |
| `UNIQ_FP_BUDGET_S` | `1200.0` |  |
| `UNIQ_SESSION_S` | `8.75 * 3600` |  |
| `ENABLE_NPX` | `False` |  |
| `NPX_RANK1` | `True` |  |
| `NPX_LAM` | `0.35` |  |
| `NPX_GAMMA` | `1.5` |  |
| `NPX_CLIP` | `4.0` |  |
| `NPX_LEAD_MAX` | `0.02` |  |
| `NPX_ALT_MIN` | `0.60` |  |
| `NPX_ALT_DEPTH` | `5` |  |
| `NPX_N_TRAIN` | `25000` |  |
| `NPX_BUDGET_S` | `1200.0` |  |
| `NPX_SESSION_S` | `8.72 * 3600` |  |
| `ENABLE_E180X` | `False` |  |
| `E180X_TIER_B` | `True` |  |
| `E180X_BUDGET_S` | `900.0` |  |
| `E180X_SESSION_S` | `8.80 * 3600` |  |

## 各模块 session 时间上限

| 变量 | 值 |
|---|---|
| `APRIOR_SESSION_S` | `8.65 * 3600` |
| `E180X_SESSION_S` | `8.80 * 3600` |
| `FR325_SESSION_S` | `8.2 * 3600  # Hard session guard before APRIOR/UNIQ/E180X and 9h Kaggle GPU limit` |
| `N1C_DL1_SESSION_S` | `8.2 * 3600  # Hard session guard before Stage 7/7b/7c & 9h Kaggle GPU limit` |
| `NPX_SESSION_S` | `8.72 * 3600` |
| `P5_TAIL_SESSION_S` | `8.0 * 3600  # Hard session guard leaving time for FR 3-25, APRIOR, UNIQ, and E180X` |
| `UNIQ_SESSION_S` | `8.75 * 3600` |

## 阶段预算

| 变量 | 值 |
|---|---|
| `APRIOR_BUDGET_S` | `1500.0` |
| `E180X_BUDGET_S` | `900.0` |
| `FR325_BUDGET_S` | `2400.0       # Max wall-clock budget for FR 3-25 fragment featurization & scoring` |
| `N1C_DL1_BUDGET_S` | `1800.0     # Max wall-clock budget for D-L1 train library + 2-step reranking` |
| `NPX_BUDGET_S` | `1200.0` |
| `P5_TAIL_BUDGET_S` | `5400.0     # Max wall-clock budget for Engine 1 P5 rerun + atomic merge` |
| `UNIQ_BUDGET_S` | `1800.0` |
| `UNIQ_FP_BUDGET_S` | `1200.0` |
