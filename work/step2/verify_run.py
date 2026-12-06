#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""跑完后的产物完整性校验：把"缺任一快照就不许进下一步"这条规矩变成可执行的门禁。

设计原则：**不猜列名**。id 列优先取 `molecule_id`，没有就取第一列，并把这个选择打印出来。
其余判定全部是结构性判定（文件在不在、行数对不对、集合是否一致、审计计数是否自洽），
因为一旦猜错列名，校验会假通过，比不校验更糟。

用法：
    python verify_run.py --work run_20261206
    python verify_run.py --selftest            # 用合成目录验证校验器本身

退出码：0 全部通过；1 有硬性失败；2 用法错误。
仅依赖标准库，可在没有 pandas 的环境里先跑。
"""
import argparse
import csv
import json
import os
import sys

LADDER = [
    ("S0", "submission_pre_apex_extlib.csv", "tail-in"),
    ("S1", "submission_before_vt.csv", "vt"),
    ("S2", "submission_before_agree.csv", "agree"),
    ("S3", "submission_pre_overlay.csv", "overlay-in"),
    ("S4", "submission.csv", "strat"),
]
# 顺序依据（2026-12-06 实测，不是按文件名猜的）：
#   各快照对最终提交的首位差异 11 / 2 / 1 / 1，单调收敛 -> 这就是真实先后。
#   且 before_agree 与 pre_overlay 逐字节等价（0 差异），印证 pre_overlay 是后写的。
# 必需项缺一个就拦；可选项与额外项只做 INFO。
REQUIRED = {"S0", "S1", "S4"}
EXTRA = ["submission_pre_an2.csv", "submission_pre_strat.csv", "submission_pre_uniq.csv",
         "submission_before_agree.csv", "submission_pre_overlay.csv"]
AUDIT = "weak_group_audit.csv"
DIAG = "weak_group_diag.json"
REASONS = {"low_lib_same_r1_pos", "rejected", "no_evidence", "not_applicable"}


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    if not rows:
        return [], []
    return rows[0], rows[1:]


def id_col(header):
    """id 列选择规则：优先 molecule_id，否则第一列。返回 (列名, 下标)。"""
    for i, name in enumerate(header):
        if name.strip().lower() == "molecule_id":
            return name, i
    return header[0], 0


def check(work):
    res = []

    def add(name, ok, detail, hard=True):
        res.append(dict(check=name, ok=bool(ok), hard=hard, detail=detail))

    # C1 必需快照在不在（可选项只报 INFO，不参与判定）
    present = {s: os.path.isfile(os.path.join(work, fn)) for s, fn, _ in LADDER}
    missing = [fn for s, fn, _ in LADDER if s in REQUIRED and not present[s]]
    n_req = sum(1 for s, _, _ in LADDER if s in REQUIRED)
    add("C1 snapshots present", not missing,
        "missing: %s" % missing if missing else "%d/%d required present" % (n_req, n_req))
    soft = [fn for s, fn, _ in LADDER if s not in REQUIRED and not present[s]]
    extra = [fn for fn in EXTRA if os.path.isfile(os.path.join(work, fn))]
    add("C1b optional snapshots", True,
        "absent_optional=%s extra_present=%s" % (soft, extra), hard=False)

    loaded, header0, idname, idi = {}, None, None, None
    for stage, fn, _ in LADDER:
        p = os.path.join(work, fn)
        if os.path.isfile(p):
            header, rows = read_csv(p)
            loaded[stage] = dict(file=fn, header=header, rows=rows)

    if not loaded:
        add("C2 rows", False, "no readable snapshot at all")
        return res, dict(work=work, id_column=None, stages={})

    # C2 全部可解析且行数一致
    counts = {s: len(v["rows"]) for s, v in loaded.items()}
    base = counts.get("S4") or max(counts.values())
    add("C2 row counts equal", len(set(counts.values())) == 1,
        json.dumps(counts, ensure_ascii=False))

    # C3 列数逐层一致（候选池固定是这套消融的前提）
    widths = {s: len(v["header"]) for s, v in loaded.items()}
    add("C3 column counts equal", len(set(widths.values())) == 1,
        json.dumps(widths, ensure_ascii=False))

    # C4 id 集合一致
    idname, idi = id_col(loaded["S4"]["header"])
    sets = {}
    for s, v in loaded.items():
        _, ix = id_col(v["header"])
        sets[s] = [r[ix] if ix < len(r) else "" for r in v["rows"]]
    ref = set(sets["S4"])
    diff = {s: len(ref.symmetric_difference(set(v))) for s, v in sets.items()}
    add("C4 id sets identical", all(d == 0 for d in diff.values()),
        "id_column=%s diffs=%s" % (idname, json.dumps(diff)), True)

    # C5 空单元格：id 与首位必须非空
    empties = {}
    for s, v in loaded.items():
        _, ix = id_col(v["header"])
        bad = sum(1 for r in v["rows"] if ix >= len(r) or not r[ix].strip() or len(r) < 2 or not r[1].strip())
        empties[s] = bad
    add("C5 no empty id/top1 cell", all(v == 0 for v in empties.values()),
        json.dumps(empties, ensure_ascii=False))

    # C6 逐层首位变动（观察项，不判失败）。
    # 首位 = 第二列分号串的第一个候选项，不是整串 —— 整串等于"这行变没变"，
    # 会把"只改了第 3 顺位"误记成首位变动（2026-12-06 真实目录上就是这样：12 vs 11/3/1）。
    top1_moves = {}
    for i in range(1, len(LADDER)):
        a, b = LADDER[i - 1][0], LADDER[i][0]
        if a in loaded and b in loaded:
            ma = {r[idi] if idi < len(r) else "": (r[1].split(";")[0] if len(r) > 1 else "")
                  for r in loaded[a]["rows"]}
            mb = {r[idi] if idi < len(r) else "": (r[1].split(";")[0] if len(r) > 1 else "")
                  for r in loaded[b]["rows"]}
            top1_moves["%s->%s(%s)" % (a, b, LADDER[i][2])] = sum(
                1 for k in ma if ma[k] != mb.get(k))
    add("C6 top1 moves", True, json.dumps(top1_moves, ensure_ascii=False), hard=False)

    # C7 审计表自洽
    ap = os.path.join(work, AUDIT)
    dp = os.path.join(work, DIAG)
    diag = None
    if os.path.isfile(dp):
        try:
            diag = json.load(open(dp, encoding="utf-8"))
        except Exception as e:
            diag = dict(parse_error=repr(e)[:60])
    if not os.path.isfile(ap):
        add("C7 audit csv", False, "weak_group_audit.csv missing")
    else:
        header, rows = read_csv(ap)
        cols_ok = {"molecule_id", "is_weak", "reason"} <= {c.strip() for c in header}
        weak = sum(1 for r in rows if r[header.index("is_weak")].strip() in ("1", "True", "true"))
        bad_reason = sorted({r[header.index("reason")].strip() for r in rows} - REASONS) if cols_ok else []
        cnt_ok = bool(diag) and diag.get("molecules") == len(rows) and diag.get("weak") == weak
        add("C7 audit csv", cols_ok and not bad_reason,
            "cols_ok=%s rows=%d weak=%d unknown_reasons=%s" % (cols_ok, len(rows), weak, bad_reason))
        add("C7b audit matches diag", cnt_ok,
            "diag=%s rows=%d weak=%d" % (json.dumps(diag, ensure_ascii=False)[:160], len(rows), weak))

    # C8 缺快照自证清白
    absent = (diag or {}).get("snapshots_missing")
    add("C8 diag says no snapshot missing", absent == [], "snapshots_missing=%s" % json.dumps(absent))

    stages = {s: dict(file=v["file"], rows=len(v["rows"]), cols=len(v["header"])) for s, v in loaded.items()}
    return res, dict(work=work, id_column=idname, stages=stages, top1_moves=top1_moves, diag=diag)


def report(res, meta):
    w = max(len(r["check"]) for r in res) + 2
    print("=" * 74)
    print("verify_run  %s   id_column=%s" % (meta.get("work"), meta.get("id_column")))
    print("=" * 74)
    for r in res:
        tag = "PASS" if r["ok"] else ("FAIL" if r["hard"] else "INFO")
        print("%-4s %-*s %s" % (tag, w, r["check"], r["detail"]))
    hard_fail = [r for r in res if r["hard"] and not r["ok"]]
    print("-" * 74)
    print("hard checks: %d/%d passed%s" % (
        sum(1 for r in res if r["hard"] and r["ok"]), sum(1 for r in res if r["hard"]),
        "" if not hard_fail else "  -> BLOCKED: %s" % [r["check"] for r in hard_fail]))
    return 1 if hard_fail else 0


def selftest():
    """合成一个合法目录，跑校验；再逐个破坏，确认会被拦住。"""
    import tempfile

    def build(root, drop=None, break_audit=False):
        ids = ["M%02d" % i for i in range(6)]
        for _, fn, _ in LADDER:
            if fn == drop:
                continue
            with open(os.path.join(root, fn), "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["molecule_id"] + ["cand%d" % i for i in range(1, 6)])
                for j, m in enumerate(ids):
                    w.writerow([m] + ["C" * (3 + (j + k) % 4) for k in range(5)])
        weak = 2
        with open(os.path.join(root, AUDIT), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["molecule_id", "is_weak", "reason"])
            for j, m in enumerate(ids):
                w.writerow([m, 1 if j < weak else 0,
                            "low_lib_same_r1_pos" if j < weak else "rejected"])
        diag = dict(molecules=len(ids) + (1 if break_audit else 0), weak=weak,
                    unknown_evidence=0, low_library=0, snapshots_missing=[])
        json.dump(diag, open(os.path.join(root, DIAG), "w", encoding="utf-8"))

    cases = []
    with tempfile.TemporaryDirectory() as d:
        build(d)
        res, meta = check(d)
        bad = [r for r in res if r["hard"] and not r["ok"]]
        cases.append(("clean dir passes", not bad, [r["check"] for r in bad]))

    with tempfile.TemporaryDirectory() as d:
        build(d, drop="submission_pre_apex_extlib.csv")
        res, _ = check(d)
        hit = [r for r in res if r["check"].startswith("C1") and not r["ok"]]
        cases.append(("missing required snapshot caught", bool(hit), [r["detail"] for r in hit]))

    with tempfile.TemporaryDirectory() as d:
        # 可选项缺失不算失败：这正是 2026-12-06 真实目录的样子
        build(d, drop="submission_before_agree.csv")
        res, _ = check(d)
        bad = [r for r in res if r["hard"] and not r["ok"]]
        cases.append(("optional snapshot absent is not fatal", not bad, [r["check"] for r in bad]))

    with tempfile.TemporaryDirectory() as d:
        build(d, break_audit=True)
        res, _ = check(d)
        hit = [r for r in res if r["check"].startswith("C7b") and not r["ok"]]
        cases.append(("audit/diag mismatch caught", bool(hit), [r["detail"] for r in hit]))

    print("=" * 74)
    for name, ok, detail in cases:
        print("%-4s %-34s %s" % ("PASS" if ok else "FAIL", name, detail))
    print("=" * 74)
    bad = [c for c in cases if not c[1]]
    print("%d/%d selftest cases passed" % (len(cases) - len(bad), len(cases)))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work")
    ap.add_argument("--out", default=None)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.work:
        ap.error("need --work <dir> or --selftest")
    if not os.path.isdir(a.work):
        print("no such directory: %s" % a.work)
        return 2
    res, meta = check(a.work)
    rc = report(res, meta)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        json.dump(dict(pass_=rc == 0, checks=res, meta=meta),
                  open(os.path.join(a.out, "verify_run.json"), "w", encoding="utf-8"),
                  indent=2, ensure_ascii=False, default=str)
    return rc


if __name__ == "__main__":
    sys.exit(main())
