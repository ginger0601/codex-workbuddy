#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 2b：首位门控。决定"要不要把当前首位换成引擎主张的首位"，并把每次决定的原因记账。

设计原则：证据表的列名不做假设。脚本启动先打印真实 schema 与关键列的可得性，
缺列就降级跳过并记 skipped，不猜列名、不静默补零。

用法：
    python gates.py --work /kaggle/working --out report_gates
    python gates.py --work /kaggle/working --labels dev_labels.csv --sweep

--sweep 会枚举门控阈值的组合，输出"换位数 / 换对 / 换错 / 净 MRR"；
没有 --labels 时只出换位与库谱分差分布（换对换错判不了，就不填）。
"""
import argparse
import itertools
import json
import os
import sys

REQ = ["molecule_id", "library_max", "main_rank", "metric_key"]
OPT = {"adduct": ("adduct",), "diag_frag": ("diag", "frag", "neutral_loss", "nl_")}


def canon(s):
    try:
        from rdkit import Chem
        m = Chem.MolFromSmiles(s)
        return Chem.MolToSmiles(m) if m is not None else None
    except Exception:
        return s


def molecule_features(ev, sub, key_fn):
    """把证据表折成每分子一行：当前首位、引擎首位、库谱分差、可选门控特征。"""
    rows = {}
    cols = set(ev.columns)
    has_adduct = any(c in cols for c in OPT["adduct"])
    diag_cols = [c for c in cols if any(t in c.lower() for t in OPT["diag_frag"])]
    for mid, g in ev.groupby("molecule_id", sort=False):
        base = sub.get(str(mid))
        if not base:
            continue
        lead = base[0]
        lib_by_key = dict(zip(g.metric_key.astype(str), g.library_max.astype(float)))
        lead_lib = lib_by_key.get(key_fn(lead))
        mains = g[g.main_rank.astype(float) == 1] if "main_rank" in cols else g.iloc[:0]
        cand = None
        for _, r in mains.iterrows():
            k = str(r.metric_key)
            if key_fn(lead) != k:
                cand = dict(key=k, lib=float(r.library_max),
                            adduct=(str(r.adduct) if has_adduct else None),
                            diag=({c: r[c] for c in diag_cols} if diag_cols else None))
                break
        rows[str(mid)] = dict(lead_key=key_fn(lead), lead_lib=lead_lib, cand=cand,
                              lib_max=float(g.library_max.max()), in_list=len(base),
                              mapped=lead_lib is not None)
    return rows, dict(has_adduct=has_adduct, diag_cols=diag_cols)


def decide(f, tau_lib, shield, gap_min, adduct_ok, use_diag):
    """返回 (是否换位, 原因)。每条门控独立可关，便于单因素消融。"""
    if f["cand"] is None:
        return False, "no_alternative"
    ll, cl = f["lead_lib"], f["cand"]["lib"]
    if ll is None:
        return False, "lead_unmapped"
    if shield is not None and ll >= shield:
        return False, "G1_shield_lib_ge_%.2f" % shield
    if f["lib_max"] >= tau_lib:
        return False, "G2_library_hit"
    if cl < ll + gap_min:
        return False, "G3_gap_lt_%.3f" % gap_min
    if use_diag and adduct_ok and f["cand"].get("adduct") not in adduct_ok:
        return False, "G4_adduct_mismatch"
    return True, "swap"


def evaluate(feats, labels, weak, tau_lib, shield, gap_min, adduct_ok, use_diag):
    stats = dict(swaps=0, better=0, worse=0, net_mrr=0.0, weak_swaps=0, reasons={})
    for mid, f in feats.items():
        ok, why = decide(f, tau_lib, shield, gap_min, adduct_ok, use_diag)
        stats["reasons"][why] = stats["reasons"].get(why, 0) + 1
        if not ok:
            continue
        stats["swaps"] += 1
        if mid in weak:
            stats["weak_swaps"] += 1
        if labels and mid in labels:
            old = 1 if f["lead_key"] == canon(labels[mid]) else None
            new = 1 if f["cand"]["key"] == canon(labels[mid]) else None
            if old or new:
                stats["net_mrr"] += (new or 0) - (old or 0)
                if new and not old:
                    stats["better"] += 1
                elif old and not new:
                    stats["worse"] += 1
    stats["net_mrr"] = round(stats["net_mrr"], 6)
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/kaggle/working")
    ap.add_argument("--out", default="report_gates")
    ap.add_argument("--labels", default=None)
    ap.add_argument("--weak-audit", default=None)
    ap.add_argument("--tau-lib", type=float, default=0.825)
    ap.add_argument("--shield", type=float, default=0.90)
    ap.add_argument("--gap-min", type=float, default=0.05)
    ap.add_argument("--sweep", action="store_true")
    a = ap.parse_args()

    try:
        import pandas as pd
    except ImportError:
        print("[env] pandas/pyarrow 缺失：本脚本在 Kaggle 端运行（本地只有 stdlib）")
        return 3
    ev = pd.read_parquet(os.path.join(a.work, "frozen_candidate_evidence.parquet"))
    sub_df = pd.read_csv(os.path.join(a.work, "submission.csv"), dtype=str, keep_default_na=False)
    print("[schema] evidence columns:", sorted(ev.columns), flush=True)
    missing = [c for c in REQ if c not in ev.columns]
    if missing:
        print("[schema] FATAL missing required columns:", missing)
        return 2

    sub = {str(m): [t for t in str(s).split(";") if t] for m, s in zip(sub_df.molecule_id, sub_df.smiles)}
    if RDKIT:
        def key_fn(s):
            from rdkit import Chem
            m = Chem.MolFromSmiles(s)
            return Chem.MolToInchiKey(m)[:14] if m is not None else s
    else:
        key_fn = lambda s: s

    feats, env = molecule_features(ev, sub, key_fn)
    mapped = sum(1 for f in feats.values() if f["mapped"])
    cov = mapped / max(len(feats), 1)
    print(f"[join] rank1 -> metric_key coverage {cov:.3f} ({mapped}/{len(feats)}); "
          f"adduct={env['has_adduct']} diag_cols={env['diag_cols'][:5]}", flush=True)
    if cov < 0.95:
        print("[join] WARN coverage low: key_fn assumption (InChIKey14) needs检查, 下一步按实际 key 调整")

    labels, weak = {}, set()
    if a.labels and os.path.exists(a.labels):
        d = pd.read_csv(a.labels, dtype=str, keep_default_na=False)
        labels = dict(zip(d.iloc[:, 0].astype(str), d.iloc[:, 1]))
    wp = a.weak_audit or os.path.join(a.work, "weak_group_audit.csv")
    if os.path.exists(wp):
        w = pd.read_csv(wp, dtype=str, keep_default_na=False)
        weak = set(w[w.is_weak.astype(str) == "1"].molecule_id.astype(str))

    adduct_ok = None
    if env["has_adduct"]:
        adduct_ok = set(ev.adduct.dropna().astype(str).unique()[:50]) if "adduct" in ev.columns else None

    grid = [dict(tau_lib=a.tau_lib, shield=s, gap_min=g, adduct_ok=adduct_ok if ua else None, use_diag=ua)
            for s, g, ua in (itertools.product([a.shield, None], [a.gap_min, 0.10], [True, False])
                             if a.sweep else [(a.shield, a.gap_min, True)])]
    out = []
    for cfg in grid:
        st = evaluate(feats, labels, weak, **cfg)
        st.update(dict(shield=str(cfg["shield"]), gap_min=cfg["gap_min"], use_diag=cfg["use_diag"],
                       labels=bool(labels)))
        out.append(st)
        print("[cfg]", json.dumps(st, ensure_ascii=False), flush=True)

    os.makedirs(a.out, exist_ok=True)
    json.dump(dict(columns=sorted(ev.columns), join_coverage=round(cov, 4), env=env,
                   configs=out, labels_used=bool(labels), weak_n=len(weak)),
              open(os.path.join(a.out, "gates.json"), "w"), indent=2)
    flat = []
    for k, v in feats.items():
        c = v.get("cand") or {}
        flat.append(dict(molecule_id=k, lead_key=v["lead_key"], lead_lib=v["lead_lib"],
                         cand_key=c.get("key"), cand_lib=c.get("lib"),
                         adduct_ok=(None if c.get("adduct") is None else 1),
                         diag_diff=None, lib_max=v["lib_max"], in_list=v["in_list"],
                         mapped=int(v["mapped"])))
    # 契约：pairwise_ranker.py 直接吃这张表
    pd.DataFrame(flat).to_csv(os.path.join(a.out, "features.csv"), index=False)
    return 0


try:
    import rdkit  # noqa: F401
    RDKIT = True
except Exception:
    RDKIT = False

if __name__ == "__main__":
    sys.exit(main())
