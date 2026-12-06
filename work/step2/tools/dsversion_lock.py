"""记录并校验 Kaggle 数据源版本。

背景：kernel 元数据的 dataset_sources 只接受 owner/slug，写成 owner/slug/versions/N
会被 CLI 拒绝（"'Invalid dataset specification .../versions/1'"），所以版本号无法在
元数据里钉死。替代方案是：把 push 时刻的版本快照存进仓库，每次 push 前跑一次
--check 做漂移检测，有变化就报出来，不让"静默用了新数据"这件事发生。

用法：
    python work/step2/tools/dsversion_lock.py            # 记录当前版本 -> work/step2/dataset_versions.json
    python work/step2/tools/dsversion_lock.py --check    # 与快照比对，有漂移返回码 1

（文件名是 dsversion_lock.py，不是 fetch_dsver.py；fetch_dsver.py 只是当初的临时草稿名，
一审 R-04-3 指出文档与实际文件名不符，此处统一。）
"""

import json
import os
import sys
import urllib.request

# 一审 R-04-3：原先写的是 tools/kernel_meta/ 与 tools/dataset_versions.json，两个路径在入库状态下都不存在。
# 元数据实际在 work/step2/kernel/，快照实际在 work/step2/dataset_versions.json，故从 tools/ 上跳一级。
STEP2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = os.path.join(STEP2, "kernel", "kernel-metadata.r1.json")
SNAP = os.path.join(STEP2, "dataset_versions.json")
TOKEN = open(os.path.expanduser("~/.kaggle/access_token"), encoding="utf-8").read().strip()


def fetch(slug):
    url = "https://www.kaggle.com/api/v1/datasets/view/%s" % slug
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer %s" % TOKEN,
        # Kaggle 对默认 python-urllib UA 返回 404，必须带一个正常 UA
        "User-Agent": "kaggle-cli/2.2.5",
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=40) as r:
        d = json.loads(r.read().decode("utf-8"))
    return dict(ref=slug, version=d.get("currentVersionNumber"),
                updated=(d.get("lastUpdated") or "")[:19],
                dataset_id=d.get("id"))


def main():
    slugs = json.load(open(META, encoding="utf-8"))["dataset_sources"]
    cur = []
    for s in slugs:
        try:
            cur.append(fetch(s))
        except Exception as e:
            cur.append(dict(ref=s, error=repr(e)[:90]))

    if "--check" not in sys.argv:
        json.dump(cur, open(SNAP, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print("recorded %d/%d -> %s" % (sum(1 for r in cur if r.get("version")), len(cur), SNAP))
        for r in cur:
            print("%-56s v%-3s %s" % (r["ref"], r.get("version", "?"), r.get("updated", r.get("error", ""))))
        return 0

    if not os.path.exists(SNAP):
        print("no snapshot to compare; run without --check first")
        return 2
    old = {r["ref"]: r for r in json.load(open(SNAP, encoding="utf-8"))}
    drift = []
    for r in cur:
        o = old.get(r["ref"])
        if not o:
            drift.append((r["ref"], "NEW", "?"))
        elif o.get("version") != r.get("version"):
            drift.append((r["ref"], o.get("version"), r.get("version")))
    if drift:
        print("DRIFT DETECTED (%d):" % len(drift))
        for ref, a, b in drift:
            print("  %-56s %s -> %s" % (ref, a, b))
        return 1
    print("no drift: %d datasets match the snapshot" % len(cur))
    return 0


if __name__ == "__main__":
    sys.exit(main())
