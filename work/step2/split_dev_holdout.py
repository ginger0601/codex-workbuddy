#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""开发集 / 独立留出集划分：按结构键分块哈希，同一结构不跨集。

为什么不用随机切：随机切会把同一分子的不同加合物、同一结构的不同谱图分到两侧，
留出集上的"提升"就有一部分是泄漏。这里以结构键（InChIKey 前 14 位，无 RDKit 时退化为
规范化 SMILES 串）为块，整块进同一侧。

只用标准库，本地可跑自测：
    python split_dev_holdout.py --selftest
真实划分：
    python split_dev_holdout.py --input train.csv --id-col molecule_id --smiles-col smiles \
        --holdout 0.3 --seed 20261206 --out split.csv
"""
import argparse
import csv
import hashlib
import json
import os
import sys


def struct_key(smiles, use_rdkit=True):
    if use_rdkit:
        try:
            from rdkit import Chem
            m = Chem.MolFromSmiles(smiles)
            if m is not None:
                return Chem.MolToInchiKey(Chem.MolToSmiles(m, isomericSmiles=False))[:14]
        except Exception:
            pass
    s = "".join(smiles.split())
    return "RAW:" + s


def bucket(key, seed, buckets=1000):
    h = hashlib.sha256(("%s|%s" % (seed, key)).encode("utf-8")).hexdigest()
    return int(h[:8], 16) % buckets


def assign(rows, id_col, smiles_col, holdout, seed, buckets=1000):
    cut = int(round(holdout * buckets))
    per_group = {}
    for r in rows:
        per_group.setdefault(struct_key(r[smiles_col]), []).append(r)
    out, stats = [], dict(groups=len(per_group), holdout_groups=0, dev_groups=0,
                          holdout_rows=0, dev_rows=0)
    for key, members in per_group.items():
        to_hold = bucket(key, seed, buckets) < cut
        stats["holdout_groups" if to_hold else "dev_groups"] += 1
        for m in members:
            out.append({id_col: m[id_col], "smiles": m[smiles_col], "struct_key": key,
                        "split": "holdout" if to_hold else "dev"})
            stats["holdout_rows" if to_hold else "dev_rows"] += 1
    return out, stats


def leak_check(assigned):
    """同一结构键只能出现在一侧；返回违规清单。"""
    seen = {}
    bad = []
    for r in assigned:
        p = seen.setdefault(r["struct_key"], r["split"])
        if p != r["split"]:
            bad.append(r["struct_key"])
    return sorted(set(bad))


def selftest():
    rows = []
    for i in range(600):
        rows.append(dict(molecule_id="M%03d" % i, smiles="C" * (i % 23) + "O" * (i // 23)))
    # 每组加一个同结构变体（写法不同、结构相同），验证不会跨集
    for i in range(0, 600, 17):
        rows.append(dict(molecule_id="V%03d" % i, smiles=("C" * (i % 23) + "O" * (i // 23)) + " "))
    a, st = assign(rows, "molecule_id", "smiles", 0.3, "20261206")
    bad = leak_check(a)
    share = st["holdout_rows"] / len(a)
    ok = (not bad) and (0.20 < share < 0.40) and st["groups"] > 20
    print(json.dumps(dict(stats=st, holdout_share=round(share, 3), leaks=len(bad), pass_=ok),
                     ensure_ascii=False))
    # 同一 seed 必须可复现
    a2, _ = assign(rows, "molecule_id", "smiles", 0.3, "20261206")
    same = [x["split"] for x in a] == [x["split"] for x in a2]
    print(json.dumps(dict(deterministic=same), ensure_ascii=False))
    return 0 if (ok and same) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--id-col", default="molecule_id")
    ap.add_argument("--smiles-col", default="smiles")
    ap.add_argument("--holdout", type=float, default=0.3)
    ap.add_argument("--seed", default="20261206")
    ap.add_argument("--out", default="split.csv")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        return selftest()
    if not a.input:
        print("need --input or --selftest")
        return 2

    with open(a.input, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assigned, st = assign(rows, a.id_col, a.smiles_col, a.holdout, a.seed)
    bad = leak_check(assigned)
    st.update(leaks=len(bad), holdout_share=round(st["holdout_rows"] / max(len(assigned), 1), 4))
    assert not bad, "structure key leaked across splits: %s" % bad[:5]
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(assigned[0].keys()))
        w.writeheader()
        w.writerows(assigned)
    with open(os.path.splitext(a.out)[0] + "_stats.json", "w") as f:
        json.dump(st, f, indent=2)
    print(json.dumps(st, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
