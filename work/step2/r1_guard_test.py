#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""R1 逻辑回归测试。只用标准库，不需要 pandas / parquet / 数据。

对照的是两套判定：
  OLD = 基线的 `_weak_group()`：rd() 缺文件返回 {}，get(m, x0) 两侧同时回落到 x0 -> 判等 -> 弱组。
  NEW = 补丁后的版本：快照里没有这个分子，就是"证据缺失"，不计入弱组。

跑法：python r1_guard_test.py   退出码 0 表示全部场景符合预期。
"""
import json

LIB_TAU = 0.825


def old_weak(rows, pr, cur, ref, lm, pos):
    """基线逻辑的复刻（只保留判等那一段）。"""
    out = set()
    for m, x in rows:
        x0 = ref.get(m, x)
        r1 = lambda s: s.split(';')[0]
        if not lm.get(m, 0.0) >= LIB_TAU and r1(pr.get(m, x0)) == r1(cur.get(m, x0)) and bool(pos.get(m, False)):
            out.add(m)
    return out, 0


def new_weak(rows, pr, cur, ref, lm, pos):
    """补丁后逻辑：证据缺失 -> unknown -> 不算弱组。"""
    out, unknown = set(), 0
    for m, x in rows:
        x0 = ref.get(m, x)
        r1 = lambda s: s.split(';')[0]
        low_lib = lm.get(m, 0.0) < LIB_TAU
        if m not in pr or m not in cur:
            unknown += 1
            continue
        if low_lib and r1(pr[m]) == r1(cur[m]) and bool(pos.get(m, False)):
            out.add(m)
    return out, unknown


def case(name, rows, pr, cur, ref, lm, pos, expect_new, expect_unknown, expect_old=None):
    o, _ = old_weak(rows, pr, cur, ref, lm, pos)
    n, unk = new_weak(rows, pr, cur, ref, lm, pos)
    ok = (n == set(expect_new)) and (unk == expect_unknown)
    if expect_old is not None:
        ok = ok and (o == set(expect_old))
    return dict(case=name, new=sorted(n), old=sorted(o), unknown=unk,
                expect_new=sorted(expect_new), expect_old=(None if expect_old is None else sorted(expect_old)),
                pass_=ok)


def should_raise(absent, strict=True, rerun=False):
    """补丁的严格档：提交运行（非 rerun）缺快照必须抛，rerun 才允许降级。"""
    return bool(absent) and strict and not rerun


POST_EXT_CANDIDATES = ('submission_pre_uniq.csv', 'submission_before_vt.csv')


def resolve_post(exists):
    """复刻补丁的版本自适应：外库之后第一个存在的快照；一个都没有就是 None。"""
    for n in POST_EXT_CANDIDATES:
        if n in exists:
            return n
    return None


def main():
    ref = {'A': 'R1;R2', 'B': 'R1;R2', 'C': 'R1;R2', 'D': 'R1;R2', 'E': 'R1;R2', 'F': 'R1;R2'}
    pos = {k: True for k in ref}
    lm = {'A': 0.10, 'B': 0.10, 'C': 0.10, 'D': 0.10, 'E': 0.90, 'F': 0.10}
    rows = [(k, v) for k, v in ref.items()]

    res = []
    # 场景 1：两路快照都在，首位没动 -> 弱组，新旧一致
    pr = {'A': 'R1;R9', 'B': 'R1;R9'}
    cur = {'A': 'R1;R9', 'B': 'R1;R9'}
    res.append(case('S1 证据齐全/首位未动', rows[:2], pr, cur, ref, lm, pos,
                    expect_new={'A', 'B'}, expect_unknown=0, expect_old={'A', 'B'}))

    # 场景 2：外库动了首位 -> 不是弱组
    cur2 = {'A': 'R9;R1', 'B': 'R1;R9'}
    res.append(case('S2 外库换了首位', rows[:2], pr, cur2, ref, lm, pos,
                    expect_new={'B'}, expect_unknown=0, expect_old={'B'}))

    # 场景 3：快照文件整个缺失（rd 返回 {}）-> 基线把所有人判成弱组，补丁全部记 unknown
    res.append(case('S3 快照文件缺失', rows[:3], {}, {}, ref, lm, pos,
                    expect_new=set(), expect_unknown=3, expect_old={'A', 'B', 'C'}))

    # 场景 4：文件在、但这个分子不在表里 -> 同样是未知
    pr4 = {'A': 'R1;R9'}
    cur4 = {'A': 'R1;R9'}
    res.append(case('S4 分子不在快照内', rows[:2], pr4, cur4, ref, lm, pos,
                    expect_new={'A'}, expect_unknown=1, expect_old={'A', 'B'}))

    # 场景 5：库谱够高 -> 无论首位如何都不是弱组
    res.append(case('S5 库谱命中高', [rows[4]], {'E': 'R1;R9'}, {'E': 'R1;R9'}, ref, lm, pos,
                    expect_new=set(), expect_unknown=0, expect_old=set()))

    # 场景 6：负离子谱 -> 不进弱组
    pos6 = dict(pos); pos6['F'] = False
    res.append(case('S6 非正离子', [rows[5]], {'F': 'R1;R9'}, {'F': 'R1;R9'}, ref, lm, pos6,
                    expect_new=set(), expect_unknown=0, expect_old=set()))

    for r in res:
        print(json.dumps(r, ensure_ascii=False))

    # 严格档（一审要求的"存在性断言"）
    strict_cases = [
        ("S7 提交运行缺快照 -> 必须抛", dict(absent=['a.csv'], strict=True, rerun=False), True),
        ("S8 rerun 缺快照 -> 降级不抛", dict(absent=['a.csv'], strict=True, rerun=True), False),
        ("S9 手动关严格档 -> 降级", dict(absent=['a.csv'], strict=False, rerun=False), False),
        ("S10 快照齐全 -> 不抛", dict(absent=[], strict=True, rerun=False), False),
    ]
    for name, kw, expect in strict_cases:
        got = should_raise(**kw)
        res.append(dict(case=name, expect_raise=expect, got_raise=got, pass_=got == expect))
        print(json.dumps(res[-1], ensure_ascii=False))

    # 2026-12-06 实测回归：本 notebook 不写 submission_pre_uniq.csv。
    # 旧清单把它当必需 -> 整轮 RuntimeError（真实发生过，44 min 处）。
    # 新逻辑：回退到 submission_before_vt.csv，不抛。
    real = {'submission_pre_apex_extlib.csv', 'submission_before_vt.csv',
            'submission_pre_overlay.csv', 'submission.csv'}
    post = resolve_post(real)
    res.append(dict(case='S11 uniq 缺失但 before_vt 在 -> 回退不抛', post=post,
                    pass_=post == 'submission_before_vt.csv'))
    print(json.dumps(res[-1], ensure_ascii=False))

    only_before = {'submission_pre_apex_extlib.csv', 'submission_before_vt.csv'}
    post2 = resolve_post(only_before)
    res.append(dict(case='S12 只剩 before_vt -> 仍可选', post=post2,
                    pass_=post2 == 'submission_before_vt.csv'))
    print(json.dumps(res[-1], ensure_ascii=False))

    none_post = {'submission_pre_apex_extlib.csv'}
    post3 = resolve_post(none_post)
    res.append(dict(case='S13 两个后置快照都没有 -> None 且提交运行必抛', post=post3,
                    raise_=should_raise([post3] if post3 is None else []),
                    pass_=post3 is None and should_raise([None])))
    print(json.dumps(res[-1], ensure_ascii=False))

    has_uniq = {'submission_pre_apex_extlib.csv', 'submission_pre_uniq.csv', 'submission_before_vt.csv'}
    post4 = resolve_post(has_uniq)
    res.append(dict(case='S14 uniq 在 -> 优先用 uniq（更贴近外库效果）', post=post4,
                    pass_=post4 == 'submission_pre_uniq.csv'))
    print(json.dumps(res[-1], ensure_ascii=False))

    bad = [r for r in res if not r['pass_']]
    print('\n%d/%d passed' % (len(res) - len(bad), len(res)))
    if bad:
        print('FAILED:', [r['case'] for r in bad])
        return 1
    print('R1 guard: OK（基线在 S3/S4 上确实把未知证据当成"首位未动"；补丁改为 unknown 不计弱组，'
          '并在提交运行缺快照时断言失败）')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
