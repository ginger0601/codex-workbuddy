#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 2c：把"规则门控"升级成"学出来的排序"，但对照组必须是规则版。

输入是 `gates.py` 落下的 `features.csv`（契约见下），不需要再碰证据表本体，
所以证据表 schema 还没钉死时也能先跑通接口。

features.csv 必需列：
    molecule_id, lead_key, lead_lib, lib_max, in_list, mapped
    cand_key, cand_lib          # 来自 gates 的 cand 展开
可选列：adduct_ok（0/1）、diag_diff（诊断碎片差异，有则用）

真值：--labels csv（molecule_id, smiles）；分集：--split csv（molecule_id, split）

三组对照，同一套 net_mrr 口径：
    RULE   gates 的 G1+G3（shield + 库谱分差）
    LOGIT  成对 logistic，特征是 pair 差值
    LGBM   LightGBM LambdaRank（缺库则跳过并标注）
"""
import argparse
import json
import os
import sys

FEATS = ["d_lib", "lead_lib", "lib_max", "d_rank_pos", "adduct_ok", "diag_diff"]


def build_pairs(df, labels, split_map=None):
    """一行一个 pair：当前首位 vs 引擎主张首位。标签 = 换成候选是否改善名次。"""
    import pandas as pd  # noqa: F401
    rows = []
    for _, r in df.iterrows():
        mid = str(r.molecule_id)
        if split_map is not None and split_map.get(mid) != "dev":
            continue
        truth = labels.get(mid)
        if not truth:
            continue
        lead_hit = 1 if str(r.lead_key) == truth else 0
        cand_hit = 1 if str(r.cand_key) == truth else 0
        if lead_hit == cand_hit:
            continue  # 两侧同对同错，没有学习信号
        rows.append(dict(molecule_id=mid,
                         d_lib=float(r.cand_lib) - float(r.lead_lib),
                         lead_lib=float(r.lead_lib), lib_max=float(r.lib_max),
                         d_rank_pos=float(r.in_list) / 25.0,
                         adduct_ok=float(r.get("adduct_ok", 0) or 0),
                         diag_diff=float(r.get("diag_diff", 0) or 0),
                         y=int(cand_hit > lead_hit),
                         w=1.0))
    return rows


def eval_choice(pairs, pred_swap):
    """换对 / 换错 / 净额。

    这里只算"换了几次、对了几个"；ΔRR 要完整列表才能算，由 stage_ablation 出，
    两处不混用同一栏名，避免拿 ±1 的粗算冒充 MRR。
    """
    better = worse = 0
    for p, swap in zip(pairs, pred_swap):
        if not swap:
            continue
        if p["y"] == 1:
            better += 1
        else:
            worse += 1
    return dict(swaps=better + worse, better=better, worse=worse, net_hits=better - worse,
                precision=round(better / max(better + worse, 1), 4))


def run_rule(pairs, gap_min=0.05):
    return [1 if (p["d_lib"] >= gap_min and p["lib_max"] < 0.825) else 0 for p in pairs]


def run_logit(pairs, seed=0):
    try:
        from sklearn.linear_model import LogisticRegression
    except ImportError:
        return None, "sklearn missing"
    X = [[p[f] for f in FEATS] for p in pairs]
    y = [p["y"] for p in pairs]
    if len(set(y)) < 2:
        return None, "single class in dev pairs"
    m = LogisticRegression(max_iter=1000, C=1.0, random_state=seed).fit(X, y)
    proba = [m.predict_proba(x)[0][1] for x in X]
    return [1 if q >= 0.5 else 0 for q in proba], dict(coef=dict(zip(FEATS, map(lambda v: round(float(v), 4), m.coef_[0]))))


def run_lgbm(pairs, seed=0):
    try:
        import lightgbm as lgb
    except ImportError:
        return None, "lightgbm missing"
    try:
        import numpy as np
        X = np.array([[p[f] for f in FEATS] for p in pairs], dtype=float)
        y = np.array([p["y"] for p in pairs])
        ds = lgb.Dataset(X, label=y, group=[len(y)])
        m = lgb.train(dict(objective="lambdarank", metric="ndcg", ndcg_eval_at=[25],
                           learning_rate=0.05, num_leaves=7, verbosity=-1, seed=seed), ds, 60)
        score = m.predict(X)
        return [1 if q >= 0.5 else 0 for q in score], dict(trees=m.num_trees())
    except Exception as e:  # noqa: BLE001
        return None, "lgbm failed: %s" % e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features", default="report_gates/features.csv")
    ap.add_argument("--labels", required=True)
    ap.add_argument("--split", default=None)
    ap.add_argument("--out", default="report_rank")
    ap.add_argument("--gap-min", type=float, default=0.05)
    a = ap.parse_args()

    try:
        import pandas as pd
    except ImportError:
        print("[env] pandas 缺失：本脚本在 Kaggle 端运行")
        return 3
    if not os.path.exists(a.features):
        print("[input] features.csv missing:", a.features)
        return 2

    df = pd.read_csv(a.features)
    need = {"molecule_id", "lead_key", "cand_key", "lead_lib", "cand_lib", "lib_max", "in_list"}
    lack = need - set(df.columns)
    if lack:
        print("[schema] features.csv 缺列:", sorted(lack))
        return 2
    lab = pd.read_csv(a.labels, dtype=str, keep_default_na=False)
    labels = dict(zip(lab.iloc[:, 0].astype(str), lab.iloc[:, 1]))
    split_map = None
    if a.split and os.path.exists(a.split):
        sp = pd.read_csv(a.split, dtype=str)
        split_map = dict(zip(sp.molecule_id.astype(str), sp.split.astype(str)))

    pairs = build_pairs(df, labels, split_map)
    print(f"[pairs] {len(pairs)} pairs（开发集、两侧一成一错）", flush=True)
    if not pairs:
        print("[pairs] 没配对可学：检查 labels 覆盖与 split 是否全落在 holdout")
        return 0

    results = {}
    results["RULE"] = eval_choice(pairs, run_rule(pairs, a.gap_min))
    for name, fn in (("LOGIT", run_logit), ("LGBM", run_lgbm)):
        pred, note = fn(pairs)
        results[name] = eval_choice(pairs, pred) if pred is not None else dict(skipped=str(note))
        if pred is not None and isinstance(note, dict):
            results[name].update(note)

    os.makedirs(a.out, exist_ok=True)
    json.dump(dict(pairs=len(pairs), gap_min=a.gap_min, results=results),
              open(os.path.join(a.out, "rank_eval.json"), "w"), indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
