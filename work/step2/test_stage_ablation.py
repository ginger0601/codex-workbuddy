#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""消融台的验真测试：造一套名次已知的梯子，看它算出来的指标对不对。

不测"分数高不高"，只测"同一份输入，算出来的 MRR / Top-1 / Recall 与手算一致"。
梯子设计成 40 个分子，名次全部可控，期望值可以闭着手算出来：

    L0 全员真结构在第 3 名                          MRR = 1/3
    L1 overlay：10 个提到第 1 名                      MRR = 0.5
    L2 an2：    再 4 个提到第 1 名                    MRR = 0.566667
    L3 icegl：  2 个从第 1 名退到第 2 名              MRR = 0.541667
    L4 strat：  2 个从第 1 名退回第 3 名（弱组回退）  MRR = 0.508333

跑法：python test_stage_ablation.py（需要 pandas；RDKit 可选）
"""
import json
import os
import subprocess
import sys
import tempfile

N = 40
WEAK = {"m%d" % i for i in range(8)}


def truth(mid):
    i = int(mid[1:])
    return "OC" + "C" * i


def distractors():
    return ["C" * (k + 1) + "N" for k in range(1, 25)]


def row(mid, rank):
    ds = distractors()
    lst = ds[:]
    lst.insert(rank - 1, truth(mid))
    return ";".join(lst[:25])


def ladder():
    """返回 {阶段: {分子: 名次}}，按 round 1 的梯子顺序。"""
    st = {}
    st["pre_overlay"] = {m: 3 for m in ["m%d" % i for i in range(N)]}
    st["pre_an2"] = dict(st["pre_overlay"])
    for i in range(10):
        st["pre_an2"]["m%d" % i] = 1
    st["pre_icegl2"] = dict(st["pre_an2"])
    for i in range(10, 14):
        st["pre_icegl2"]["m%d" % i] = 1
    st["pre_strat"] = dict(st["pre_icegl2"])
    st["pre_strat"]["m0"] = 2
    st["pre_strat"]["m1"] = 2
    st["final"] = dict(st["pre_strat"])
    st["final"]["m2"] = 3
    st["final"]["m3"] = 3
    return st


FILES = {"pre_overlay": "submission_pre_overlay.csv", "pre_an2": "submission_pre_an2.csv",
         "pre_icegl2": "submission_pre_icegl2.csv", "pre_strat": "submission_pre_strat.csv",
         "final": "submission.csv"}

EXPECT = {
    "pre_overlay": dict(top1=0.0, recall25=1.0, mrr25=1 / 3),
    "pre_an2": dict(top1=0.25, recall25=1.0, mrr25=(10 + 30 / 3) / N),
    "pre_icegl2": dict(top1=0.35, recall25=1.0, mrr25=(14 + 26 / 3) / N),
    "pre_strat": dict(top1=0.30, recall25=1.0, mrr25=(12 + 2 * 0.5 + 26 / 3) / N),
    "final": dict(top1=0.25, recall25=1.0, mrr25=(10 + 2 * 0.5 + 2 / 3 + 26 / 3) / N),
}

EXPECT_SWITCH = {
    "overlay": (10 + 30 / 3) - N / 3,
    "an2": 4 * (1 - 1 / 3),
    "icegl": -1.0 * 2 * (1 - 0.5),
    "strat": -2 * (1 - 1 / 3),
}


def write_fixtures(d):
    import pandas as pd
    st = ladder()
    for name, fn in FILES.items():
        rows = [dict(molecule_id=m, smiles=row(m, r)) for m, r in st[name].items()]
        pd.DataFrame(rows).to_csv(os.path.join(d, fn), index=False)
    pd.DataFrame([dict(molecule_id=m, smiles=truth(m)) for m in st["final"]]).to_csv(
        os.path.join(d, "labels.csv"), index=False)
    pd.DataFrame([dict(molecule_id=m, is_weak=int(m in WEAK), reason="test") for m in st["final"]]).to_csv(
        os.path.join(d, "weak_group_audit.csv"), index=False)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    script = os.path.join(here, "stage_ablation.py")
    with tempfile.TemporaryDirectory() as d:
        write_fixtures(d)
        out = os.path.join(d, "out")
        rc = subprocess.call([sys.executable, script, "--work", d, "--out", out,
                              "--labels", os.path.join(d, "labels.csv"),
                              "--weak-audit", os.path.join(d, "weak_group_audit.csv")])
        if rc != 0:
            print("harness exit", rc)
            return 1
        rep = json.load(open(os.path.join(out, "ablation.json")))

        bad = []
        got = {s["stage"]: s for s in rep["stages"]}
        for stage, exp in EXPECT.items():
            g = got.get(stage)
            if not g:
                bad.append((stage, "missing stage"))
                continue
            for k, v in exp.items():
                if abs(float(g[k]) - v) > 1e-5:
                    bad.append((stage, k, g[k], round(v, 6)))
        print("[metrics]", {s: (got[s]["top1"], got[s]["mrr25"]) for s in got})

        deltas = {d["switch"]: d for d in rep["switch_deltas"] if d["group"] == "all"}
        for sw, exp in EXPECT_SWITCH.items():
            v = deltas.get(sw, {}).get("net_mrr")
            if v is None or abs(float(v) - exp) > 1e-5:
                bad.append(("switch", sw, v, round(exp, 6)))
        print("[switch]", {k: v["net_mrr"] for k, v in deltas.items()})

        groups = {(g["stage"], g["group"]): g for g in rep["group_metrics"]}
        if ("final", "weak") not in groups or ("final", "nonweak") not in groups:
            bad.append(("groups", "weak/nonweak split missing"))
        else:
            w, nw = groups[("final", "weak")], groups[("final", "nonweak")]
            if w["n"] + nw["n"] != N:
                bad.append(("groups", "split size", w["n"] + nw["n"]))
            print("[groups] weak", w, "\n[groups] nonweak", nw)

        ok = not bad
        print(("PASS" if ok else "FAIL") + " · %d checks, %d failures" % (
            len(EXPECT) * 3 + len(EXPECT_SWITCH) + 2, len(bad)))
        if bad:
            for b in bad:
                print("  ", b)
        return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
