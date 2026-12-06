#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""用 run01 的真实快照复算 RUN-01.md 里的数字，供二审直接核对。

跑法（需要 pandas + pyarrow）：
    python repro_weak_group.py --dir run01

做的事：
  1. 逐级列出"行变化 / 首位变动"，复现 12/400 那张表；
  2. 复算 `library_max` 分布与弱组规模（低库谱 ∧ 首位未动），复现 388；
  3. 打印离子模式一项的状态 —— test.parquet 不在仓库里，所以这一步只能标记 skipped，
     不猜、不假装算过。这一点决定了 388 是上界还是精确值。
"""
import argparse
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="run01")
    ap.add_argument("--tau", type=float, default=0.825)
    a = ap.parse_args()
    try:
        import pandas as pd
    except Exception as exc:  # noqa: BLE001
        print("pandas required:", exc)
        return 2

    d = a.dir
    # 真实先后（2026-12-06 实测：各快照对最终的首位差异 11/2/1/1 单调收敛，
    # 且 before_agree 与 pre_overlay 逐字节等价）
    ladder = [("pre_apex_extlib", "submission_pre_apex_extlib.csv"),
              ("before_vt", "submission_before_vt.csv"),
              ("before_agree", "submission_before_agree.csv"),
              ("pre_overlay", "submission_pre_overlay.csv"),
              ("final", "submission.csv")]
    data = {}
    for name, f in ladder:
        p = os.path.join(d, f)
        if not os.path.exists(p):
            print("missing %s -- skip" % p)
            continue
        s = pd.read_csv(p, dtype=str, keep_default_na=False)
        data[name] = dict(zip(s.molecule_id, s.smiles))
    names = [n for n, _ in ladder if n in data]
    if len(names) < 2:
        print("not enough snapshots")
        return 3

    print("## 1. 逐级结构差异")
    print("| 切换 | 行变化 | 首位变动 | 占比 |")
    print("| --- | --- | --- | --- |")
    for x, y in zip(names, names[1:]):
        A, B = data[x], data[y]
        ids = set(A) | set(B)
        row = sum(1 for m in ids if A.get(m) != B.get(m))
        top = sum(1 for m in ids if (A.get(m, "") or "").split(";")[0] != (B.get(m, "") or "").split(";")[0])
        print("| %s -> %s | %d | %d | %d/%d |" % (x, y, row, top, row, len(ids)))

    ev = os.path.join(d, "frozen_candidate_evidence.parquet")
    if not os.path.exists(ev):
        print("\nevidence parquet missing -- cannot recompute weak group")
        return 4
    df = pd.read_parquet(ev, columns=["molecule_id", "library_max"])
    lm = df.groupby("molecule_id").library_max.max().to_dict()
    sub = pd.read_csv(os.path.join(d, "submission.csv"), dtype=str, keep_default_na=False)
    pre = data.get("pre_apex_extlib", {})
    post = data.get("before_vt", {})
    r1 = lambda s: (s or "").split(";")[0]  # noqa: E731
    low = same = weak = 0
    for m in sub.molecule_id:
        L = lm.get(m, 0.0)
        if L < a.tau:
            low += 1
        if m in pre and m in post:
            if r1(pre[m]) == r1(post[m]):
                same += 1
                if L < a.tau:
                    weak += 1
    print("\n## 2. 弱组复算（未过滤离子模式）")
    print("| 指标 | 值 |")
    print("| --- | --- |")
    print("| 分子数 | %d |" % len(sub))
    print("| library_max < %.3f | %d |" % (a.tau, low))
    print("| 首位(pre_apex_extlib) == 首位(before_vt) | %d |" % same)
    print("| 弱组（两者都满足） | %d |" % weak)
    print("\n## 3. 离子模式过滤")
    print("status: skipped -- test.parquet（含 ionization_mode）不在仓库内，不猜。"
          "所以上面的弱组是**上界**；精确值需要把 test.parquet 放进 --dir 再跑一次。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
