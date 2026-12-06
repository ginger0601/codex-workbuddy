#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第 2 步消融台：用基线自己产出的阶段快照，把三个尾部模块拆开逐块评估。

基线在运行时会按顺序落下这些文件（都在 /kaggle/working）：

    submission_pre_overlay.csv   <- 分子式共识 overlay 之前
    submission_pre_an2.csv       <- overlay 之后、AN2 之前
    submission_pre_icegl2.csv    <- AN2 之后、ICE+GL 融合之前
    submission_pre_strat.csv     <- 融合之后、STRAT 分组回退之前
    submission.csv               <- 终版

四段差值就是四个开关的独立效果：

    overlay = pre_an2 - pre_overlay
    an2     = pre_icegl2 - pre_an2
    icegl   = pre_strat - pre_icegl2
    strat   = submission - pre_strat

候选池是同一套（这些尾部模块只改排序、不加候选），所以这是"固定候选池"的纯排序消融。

用法（Kaggle 端，需 pandas，RDKit 可选）：
    python stage_ablation.py --work /kaggle/working --comp /kaggle/input/<comp> \
        --labels dev_labels.csv --out report

    --labels 是可选的。没有真值时只出结构统计（首位换了几次、换位分布、重复结构），
    MRR / Top-1 / Recall 留空 —— 不拿近似值充数。
"""
import argparse
import json
import os
import sys

LADDER = [
    ("pre_overlay", "submission_pre_overlay.csv", None),
    ("pre_an2", "submission_pre_an2.csv", "overlay"),
    ("pre_icegl2", "submission_pre_icegl2.csv", "an2"),
    ("pre_strat", "submission_pre_strat.csv", "icegl"),
    ("final", "submission.csv", "strat"),
]


def canon(smiles):
    """结构键：有 RDKit 就规范化，没有就原串。"""
    if RDKIT:
        from rdkit import Chem
        m = Chem.MolFromSmiles(smiles)
        return Chem.MolToSmiles(m) if m is not None else None
    return smiles


def load_ladder(work, wanted=None):
    import pandas as pd
    stages = []
    for name, fn, switch in LADDER:
        path = os.path.join(work, fn)
        if not os.path.exists(path):
            print(f"[load] missing {fn} -> stage {name} skipped", flush=True)
            continue
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        df.columns = [c.strip().lower() for c in df.columns]
        col = "smiles" if "smiles" in df.columns else df.columns[1]
        lists = {}
        for mid, s in zip(df["molecule_id"].astype(str), df[col]):
            lists[mid] = [t for t in str(s).split(";") if t][:25]
        stages.append(dict(name=name, file=fn, switch=switch, lists=lists))
    return stages


def rank_of(truth, lst):
    key = canon(truth)
    for i, s in enumerate(lst, 1):
        if canon(s) == key:
            return i
    return None


def score(stage, labels):
    """返回该阶段的逐分子名次与汇总指标。labels 为空时只出结构统计。"""
    lists = stage["lists"]
    detail, rr, dup_rows, empty_rows = [], [], 0, 0
    for mid, lst in lists.items():
        if not lst:
            empty_rows += 1
        keys = [canon(s) for s in lst]
        if len(set(keys)) != len(keys):
            dup_rows += 1
        r = rank_of(labels[mid], lst) if (labels and mid in labels) else None
        if r:
            rr.append(1.0 / r)
        detail.append(dict(molecule_id=mid, rank=r, top1=lst[0] if lst else "", n=len(lst)))
    # 有真值时分母只算被真值覆盖的分子，未标注的分子不掺进分母
    denom = sum(1 for m in lists if labels and m in labels) if labels else 0
    out = dict(stage=stage["name"], molecules=len(lists), empty_rows=empty_rows, rows_with_dupes=dup_rows)
    if labels and denom:
        hits = [d for d in detail if d["rank"]]
        out.update(scored=len(hits), top1=round(sum(1 for d in hits if d["rank"] == 1) / denom, 6),
                   recall25=round(len(hits) / denom, 6),
                   mrr25=round(sum(rr) / denom, 6))
    return out, detail


def group_metrics(detail_by_stage, labels, weak):
    rows = []
    for name, detail in detail_by_stage.items():
        for gname, sel in (("weak", weak), ("nonweak", None)):
            ds = [d for d in detail if (d["molecule_id"] in weak) == (gname == "weak")]
            if not ds or not labels:
                continue
            hits = [d for d in ds if d["rank"]]
            rows.append(dict(stage=name, group=gname, n=len(ds), scored=len(hits),
                             top1=round(sum(1 for d in hits if d["rank"] == 1) / max(len(ds), 1), 6),
                             recall25=round(len(hits) / max(len(ds), 1), 6),
                             mrr25=round(sum(1.0 / d["rank"] for d in hits) / max(len(ds), 1), 6)))
    return rows


def switch_deltas(detail_by_stage, labels, weak):
    """一个开关一次换位：换对 / 换错 / 净 MRR，弱组与其余分子分开记。"""
    order = [n for n, _, _ in LADDER if n in detail_by_stage]
    sw = dict((n, s) for n, _, s in LADDER if s)
    rows = []
    for a, b in zip(order, order[1:]):
        da = {d["molecule_id"]: d for d in detail_by_stage[a]}
        db = {d["molecule_id"]: d for d in detail_by_stage[b]}
        for gname, keep in (("all", lambda m: True),
                            ("weak", lambda m: m in weak),
                            ("nonweak", lambda m: m not in weak)):
            better = worse = flip = 0
            net = 0.0
            for mid in set(da) & set(db):
                if not keep(mid):
                    continue
                ra, rb = da[mid]["rank"], db[mid]["rank"]
                if ra == rb:
                    continue
                if ra == 1 or rb == 1:
                    flip += 1
                if ra and rb:
                    net += 1.0 / rb - 1.0 / ra
                    if rb < ra:
                        better += 1
                    else:
                        worse += 1
                elif rb and not ra:
                    better += 1
                    net += 1.0 / rb
                elif ra and not rb:
                    worse += 1
                    net -= 1.0 / ra
            rows.append(dict(switch=sw.get(b), stage_from=a, stage_to=b, group=gname,
                             changed=better + worse, better=better, worse=worse,
                             rank1_flips=flip, net_mrr=round(net, 6),
                             scored=bool(labels)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/kaggle/working")
    ap.add_argument("--out", default="report")
    ap.add_argument("--labels", default=None, help="csv: molecule_id,smiles（真结构）")
    ap.add_argument("--weak-audit", default=None, help="weak_group_audit.csv（补丁后自动产出）")
    a = ap.parse_args()

    try:
        import pandas as pd
    except ImportError:
        print("[env] pandas 缺失：本脚本在 Kaggle 端运行（本地只有 stdlib）")
        return 3
    labels = {}
    if a.labels and os.path.exists(a.labels):
        df = pd.read_csv(a.labels, dtype=str, keep_default_na=False)
        labels = dict(zip(df.iloc[:, 0].astype(str), df.iloc[:, 1]))
    elif a.labels:
        print(f"[labels] {a.labels} not found -> structural-only mode", flush=True)

    weak = set()
    wp = a.weak_audit or os.path.join(a.work, "weak_group_audit.csv")
    if os.path.exists(wp):
        wdf = pd.read_csv(wp, dtype=str, keep_default_na=False)
        weak = set(wdf[wdf.is_weak.astype(str) == "1"].molecule_id.astype(str))
    print(f"[input] labels={len(labels)} weak={len(weak)}", flush=True)

    stages = load_ladder(a.work)
    if not stages:
        print("FATAL: no stage snapshot found in", a.work)
        return 2

    summary, details = [], {}
    for st in stages:
        s, d = score(st, labels)
        summary.append(s)
        details[st["name"]] = d

    deltas = switch_deltas(details, labels, weak)
    groups = group_metrics(details, labels, weak)

    os.makedirs(a.out, exist_ok=True)
    payload = dict(labels_used=bool(labels), weak_n=len(weak), stages=summary,
                   switch_deltas=deltas, group_metrics=groups,
                   stage_files=[(s["name"], s["file"]) for s in stages])
    with open(os.path.join(a.out, "ablation.json"), "w") as f:
        json.dump(payload, f, indent=2)

    allrows = []
    for name, d in details.items():
        for r in d:
            allrows.append(dict(stage=name, **r))
    pd.DataFrame(allrows).to_csv(os.path.join(a.out, "per_molecule_ranks.csv"), index=False)

    md = ["# 阶段消融（固定候选池）", ""]
    md.append("| 阶段 | 分子 | Top-1 | Recall@25 | MRR@25 | 空行 | 行内重复结构 |")
    md.append("|---|---|---|---|---|---|---|")
    for s in summary:
        md.append(f"| {s['stage']} | {s['molecules']} | {s.get('top1', 'N/A')} | {s.get('recall25', 'N/A')} | "
                  f"{s.get('mrr25', 'N/A')} | {s['empty_rows']} | {s['rows_with_dupes']} |")
    md += ["", "| 开关 | 组 | 换位 | 换对 | 换错 | 首位变动 | 净 MRR |", "|---|---|---|---|---|---|---|"]
    for d in deltas:
        md.append(f"| {d['switch']} | {d['group']} | {d['changed']} | {d['better']} | {d['worse']} | "
                  f"{d['rank1_flips']} | {d['net_mrr']} |")
    if not labels:
        md += ["", "> 未提供真值：上表只有结构统计，MRR 一栏为空。补 `--labels` 后才出分数类指标。"]
    open(os.path.join(a.out, "ablation_table.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md[:12]))
    return 0


try:
    import rdkit  # noqa: F401
    RDKIT = True
except Exception:
    RDKIT = False

if __name__ == "__main__":
    sys.exit(main())
