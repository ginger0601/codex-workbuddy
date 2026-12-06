#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""R1 补丁：修 `_weak_group()` 在快照文件缺失时"默认为真"的退化。

用法：
    python patch_r1.py --baseline work/step1/baseline/casmi26-0524-strat-nobg.ipynb \
                       --out work/step2/patched/casmi26-0524-strat-nobg-r1.ipynb

幂等：已含 [R1-FIX] 标记的 notebook 直接跳过，不改字节。
仅标准库，无第三方依赖。
"""
import argparse
import difflib
import hashlib
import json
import os
import sys

MARK = "[R1-FIX]"

NEW_CELL = '''# ===== Ours: the weak group (helper) =====
# The virtual tier's 'restpos' stratum, recomputed from the same files: no library match >= 0.825, the external library
# left rank 1 alone, positive spectra only. ishankarnick's board probes: in these lists the answer is at rank 1 or
# missing (ranks 2-25 hold about 0.001), while everywhere else rank 2 holds about a tenth of the score.
# {mark}
# R1 repair, two levels (一审要求"存在性断言"，同时不能把整轮运行白扔)：
#   STRICT_WEAK=True 且非 rerun  -> 必需快照缺失直接抛错，不让本轮带着错分组出 submission。这是提交运行的语义。
#   rerun（IS_RERUN 为真）或 STRICT_WEAK=False -> 降级：缺证据记 unknown，unknown 不计入弱组，全部落审计表。
# 原始缺陷：rd() 缺文件返回 {}，pr.get(m,x0) 与 cur.get(m,x0) 同时回落到 x0，判等恒真 -> 弱组膨胀。
# 2026-12-06 实测更正：本 notebook 从不写 submission_pre_uniq.csv（uniq 阶段就地改 submission.csv，
# 日志只有 [uniq] status applied）。原清单把它列为必需，导致第 43 格整轮抛错。改成
#   BEFORE_EXT = 唯一必需（外库之前）
#   POST_EXT_CANDIDATES = 外库之后的可用快照，取第一个存在的（uniq 优先，否则 before_vt）
# 两版 pipeline 都能跑，缺必需项才报。
BEFORE_EXT = 'submission_pre_apex_extlib.csv'
POST_EXT_CANDIDATES = ('submission_pre_uniq.csv', 'submission_before_vt.csv')
STRICT_WEAK = True


def _weak_group(work='/kaggle/working', lib_tau=0.825, dump=True):
    import json
    import os
    import pandas as pd
    ev = os.path.join(work, 'frozen_candidate_evidence.parquet')
    sub = pd.read_csv(os.path.join(work, 'submission.csv'), dtype=str, keep_default_na=False)
    test = pd.read_parquet(os.path.join(str(COMP), 'test.parquet'), columns=['molecule_id', 'ionization_mode'])
    lm = pd.read_parquet(ev, columns=['molecule_id', 'library_max']).groupby('molecule_id').library_max.max().to_dict()
    post = next((n for n in POST_EXT_CANDIDATES if os.path.exists(os.path.join(work, n))), None)
    absent = [n for n in (BEFORE_EXT, post) if n is None or not os.path.exists(os.path.join(work, n))]
    if post is None:
        absent = [BEFORE_EXT + ' / ' + '|'.join(POST_EXT_CANDIDATES) + ' (no post-extlib snapshot at all)']
    rerun = bool(globals().get('IS_RERUN'))
    if absent and STRICT_WEAK and not rerun:
        raise RuntimeError('[weak] snapshot(s) missing: %s -- refusing to group in the commit run; '
                           'rerun may degrade, the commit run may not' % absent)
    if absent:
        print('[weak] DEGRADED, missing=%s rerun=%s unknown counts as not-weak' % (absent, rerun), flush=True)
    rd = lambda p: (dict(pd.read_csv(p, dtype=str, keep_default_na=False).iloc[:, :2].values)
                    if os.path.exists(p) else {})
    pr, cur, ref = rd(os.path.join(work, BEFORE_EXT)), rd(os.path.join(work, post)) if post else {}, \
        rd(os.path.join(work, 'submission_before_vt.csv'))
    print('[weak] snapshots before=%s after=%s fallback=%s' % (BEFORE_EXT, post, 'submission_before_vt.csv'),
          flush=True)
    po = test.assign(p=test.ionization_mode.astype(str).str.lower().str.startswith('pos')).groupby('molecule_id').p.all().to_dict()
    r1 = lambda s: s.split(';')[0]
    weak, unknown, no_lib = set(), 0, 0
    rows = []
    for m, x in zip(sub.molecule_id, sub.smiles):
        m = str(m)
        x0 = ref.get(m, x)
        low_lib = lm.get(m, 0.0) < lib_tau
        pos = bool(po.get(m, False))
        if low_lib:
            no_lib += 1
        # R1: evidence absent in either snapshot is unknown, not "unchanged".
        if m not in pr or m not in cur:
            unknown += 1
            rows.append((m, 0, ('no_evidence' if low_lib and pos else 'not_applicable')))
            continue
        same = r1(pr[m]) == r1(cur[m])
        is_weak = int(bool(low_lib and same and pos))
        if is_weak:
            weak.add(m)
        rows.append((m, is_weak, 'low_lib_same_r1_pos' if is_weak else 'rejected'))
    diag = dict(molecules=len(sub), weak=len(weak), unknown_evidence=unknown, low_library=no_lib,
                snapshots_missing=absent)
    print('[weak]', json.dumps(diag), flush=True)
    globals()['_WEAK_DIAG'] = diag
    if dump:
        try:
            out = os.path.join(work, 'weak_group_audit.csv')
            pd.DataFrame(rows, columns=['molecule_id', 'is_weak', 'reason']).to_csv(out, index=False)
            with open(os.path.join(work, 'weak_group_diag.json'), 'w') as f:
                json.dump(diag, f, indent=2)
            print('[weak] audit written', out, flush=True)
        except Exception as e:  # audit must never break the run
            print('[weak] audit skipped:', e, flush=True)
    return weak
'''


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", default="work/step1/baseline/casmi26-0524-strat-nobg.ipynb")
    ap.add_argument("--out", default="work/step2/patched/casmi26-0524-strat-nobg-r1.ipynb")
    ap.add_argument("--diff", default="work/step2/logs/r1_cell43.diff")
    ap.add_argument("--expect-sha256", default="80965df59efccd032ba845805ce327e95fe2546d8c2c207c65afaf7ba2548e38")
    a = ap.parse_args()

    src_sha = sha256(a.baseline)
    print(f"baseline sha256 = {src_sha}")
    if a.expect_sha256 and src_sha != a.expect_sha256:
        print("FATAL: baseline hash mismatch, refusing to patch")
        return 2

    nb = json.load(open(a.baseline, encoding="utf-8"))
    hit = None
    for i, c in enumerate(nb["cells"], 1):
        s = "".join(c.get("source", []))
        if "def _weak_group(" in s:
            hit = i
            old = s
    if hit is None:
        print("FATAL: cell with _weak_group not found")
        return 3

    if MARK in old:
        print(f"cell {hit} already patched, nothing to do")
        os.makedirs(os.path.dirname(a.out), exist_ok=True)
        json.dump(nb, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    else:
        new = NEW_CELL.replace("{mark}", MARK)
        nb["cells"][hit - 1]["source"] = [ln + "\n" for ln in new.splitlines()]
        nb["cells"][hit - 1]["source"][-1] = nb["cells"][hit - 1]["source"][-1].rstrip("\n")
        os.makedirs(os.path.dirname(a.out), exist_ok=True)
        json.dump(nb, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.makedirs(os.path.dirname(a.diff), exist_ok=True)
        d = difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                 fromfile=f"cell{hit}/original", tofile=f"cell{hit}/R1-fix")
        open(a.diff, "w", encoding="utf-8").writelines(d)
        print(f"patched cell {hit} -> {a.out}")
        print(f"diff -> {a.diff}")

    out_sha = sha256(a.out)
    print(f"patched sha256 = {out_sha}")
    meta = dict(source=a.baseline, source_sha256=src_sha, patched=a.out, patched_sha256=out_sha,
                cell=hit, mark=MARK)
    os.makedirs("work/step2/logs", exist_ok=True)
    json.dump(meta, open("work/step2/logs/r1_patch_meta.json", "w"), indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
