#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""比较两个提交快照，回答"这一步到底动了什么"。

用途：消融实验的判读。E1 改的是 FR325_W，那么只需看 `submission_pre_fr325.csv` → `submission.csv`
这一步动了多少分子、rank-1 有没有动。**不动就说明这个常量是平台区，不必花提交额度。**

设计原则：只算结构量，不猜列名（沿用 verify_run.py 的规矩：优先 molecule_id，否则第一列）。
仅依赖标准库。

用法：
    python cmp_snapshots.py --a submission_pre_fr325.csv --b submission.csv --work run_e1
    python cmp_snapshots.py --a X.csv --b Y.csv --out cmp.json --csv cmp.csv
    python cmp_snapshots.py --selftest
"""
import argparse
import csv
import json
import os
import sys


def read_sub(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise SystemExit("empty file: %s" % path)
    header = rows[0]
    idx = 0
    for i, name in enumerate(header):
        if name.strip().lower() == "molecule_id":
            idx = i
            break
    out = {}
    for r in rows[1:]:
        if idx >= len(r):
            continue
        cands = [c for c in (r[1] if len(r) > 1 else "").split(";") if c]
        out[r[idx].strip()] = cands
    return out, header[idx]


def compare(a, b):
    """返回 (summary, per_molecule_rows)。a/b 都是 {molecule_id: [cand,...]}。"""
    only_a = sorted(set(a) - set(b))
    only_b = sorted(set(b) - set(a))
    common = [m for m in a if m in b]

    top1_moved = []
    list_moved = []
    rows = []
    rank_delta = {}
    for m in common:
        la, lb = a[m], b[m]
        t1a = la[0] if la else ""
        t1b = lb[0] if lb else ""
        if t1a != t1b:
            top1_moved.append(m)
        if la != lb:
            list_moved.append(m)
        if la != lb:
            # b 的新首位在 a 里原来排第几（1 起）；a 里没有则记 0 = "不在池内"
            pos = (la.index(t1b) + 1) if t1b in la else 0
            key = "outside" if pos == 0 else ("1" if pos == 1 else ("2-5" if pos <= 5 else ("6-25" if pos <= 25 else ">25")))
            rank_delta[key] = rank_delta.get(key, 0) + 1
        rows.append(dict(molecule_id=m, changed=la != lb, top1_changed=t1a != t1b,
                         old_top1=t1a, new_top1=t1b,
                         new_top1_old_rank=(la.index(t1b) + 1) if t1b in la else 0,
                         n_a=len(la), n_b=len(lb)))

    summary = dict(
        molecules_a=len(a), molecules_b=len(b),
        only_in_a=only_a, only_in_b=only_b,
        list_changed=len(list_moved), top1_changed=len(top1_moved),
        list_changed_pct=round(100.0 * len(list_moved) / max(1, len(common)), 2),
        top1_moved_ids=top1_moved[:50],
        where_new_top1_came_from=rank_delta,
        n_candidate_counts_a=sorted({len(v) for v in a.values()}),
        n_candidate_counts_b=sorted({len(v) for v in b.values()}),
    )
    return summary, rows


def report(summary, path_a, path_b):
    print("=" * 78)
    print("cmp  A=%s" % path_a)
    print("     B=%s" % path_b)
    print("=" * 78)
    print("molecules: A=%d  B=%d  only_in_A=%d  only_in_B=%d" % (
        summary["molecules_a"], summary["molecules_b"],
        len(summary["only_in_a"]), len(summary["only_in_b"])))
    print("changed rows: %d (%.2f%%)   top-1 changed: %d" % (
        summary["list_changed"], summary["list_changed_pct"], summary["top1_changed"]))
    print("candidate list lengths: A=%s  B=%s" % (
        summary["n_candidate_counts_a"], summary["n_candidate_counts_b"]))
    if summary["where_new_top1_came_from"]:
        print("new top-1 came from (old rank): %s" % json.dumps(
            summary["where_new_top1_came_from"], ensure_ascii=False))
    if summary["top1_moved_ids"]:
        print("top-1 moved on: %s" % ", ".join(summary["top1_moved_ids"][:12]))
    print("-" * 78)
    if summary["list_changed"] == 0:
        print("VERDICT: identical lists -> this stage/knob did NOT change the submission")
    elif summary["top1_changed"] == 0:
        print("VERDICT: only ranks 2-25 moved -> rank-1 untouched (APRIOR_KEEP1 style effect)")
    else:
        print("VERDICT: rank-1 moved on %d molecules -> expect a real score delta" % summary["top1_changed"])
    return 0


def selftest():
    import tempfile
    cases = []

    def write(rows, name):
        p = os.path.join(tempfile.mkdtemp(), name)
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["molecule_id", "smiles"])
            for m, c in rows:
                w.writerow([m, ";".join(c)])
        return p

    base = [("M1", ["a", "b", "c", "x"]), ("M2", ["d", "e", "f", "y"]), ("M3", ["g", "h", "i", "z"])]
    a = write(base, "a.csv")
    # 只换第 3/4 顺位：rank-1 不动
    b = write([("M1", ["a", "c", "b", "x"]), ("M2", ["d", "f", "e", "y"]), ("M3", ["g", "i", "h", "z"])], "b.csv")
    s, _ = compare(*[read_sub(p)[0] for p in (a, b)])
    cases.append(("reorder ranks 2-25 only", s["list_changed"] == 3 and s["top1_changed"] == 0,
                  "changed=%d top1=%d" % (s["list_changed"], s["top1_changed"])))

    c = write(base, "c.csv")          # 内容完全一致
    s, _ = compare(*[read_sub(p)[0] for p in (a, c)])
    cases.append(("identical -> 0 changed", s["list_changed"] == 0, "changed=%d" % s["list_changed"]))

    d = write([("M1", ["b", "a", "c", "x"]), ("M2", ["d", "e", "f", "y"]), ("M3", ["g", "h", "i", "z"])], "d.csv")
    s, _ = compare(*[read_sub(p)[0] for p in (a, d)])
    cases.append(("top-1 swap detected", s["top1_changed"] == 1 and s["where_new_top1_came_from"].get("2-5") == 1,
                  json.dumps(s["where_new_top1_came_from"])))

    e = write([("M1", ["a"]), ("M2", ["d"]), ("M9", ["z"])], "e.csv")
    s, _ = compare(*[read_sub(p)[0] for p in (a, e)])
    cases.append(("id set drift caught", s["only_in_a"] == ["M3"] and s["only_in_b"] == ["M9"],
                  "A-only=%s B-only=%s" % (s["only_in_a"], s["only_in_b"])))

    print("=" * 78)
    for name, ok, detail in cases:
        print("%-4s %-30s %s" % ("PASS" if ok else "FAIL", name, detail))
    bad = [c for c in cases if not c[1]]
    print("%d/%d selftest cases passed" % (len(cases) - len(bad), len(cases)))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a")
    ap.add_argument("--b")
    ap.add_argument("--out")
    ap.add_argument("--csv")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not (a.a and a.b):
        ap.error("need --a and --b (or --selftest)")
    sa, ia = read_sub(a.a)
    sb, ib = read_sub(a.b)
    summary, rows = compare(sa, sb)
    summary["id_column_a"], summary["id_column_b"] = ia, ib
    rc = report(summary, a.a, a.b)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
        json.dump(dict(summary=summary, rows=rows), open(a.out, "w", encoding="utf-8"),
                  indent=2, ensure_ascii=False, default=str)
        print("json -> %s" % a.out)
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print("csv  -> %s" % a.csv)
    return rc


if __name__ == "__main__":
    sys.exit(main())
