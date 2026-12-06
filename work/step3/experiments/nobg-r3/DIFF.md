# nobg-r3 改动全量 diff（入库即可复算）

预注册见 `work/step3/EXPERIMENTS-nobg-r3.md`；本节只记"实际改了什么"。
构建时刻 2026-12-07 02:16 (+08) / 2026-12-06 18:16Z。

## 1. 一句话

`AGREE_W = 0.5` → **`AGREE_W = 0.0`**，只此一处。

## 2. 逐 cell 校验（按 JSON 语义，不按字节）

| 项 | 结果 |
| --- | --- |
| cell 总数 | 45（源 45 / 产 45） |
| 有差异的 cell | **仅 cell 35** |
| `metadata` | 完全相同 |
| 差异内容 | 见下 |

```diff
--- casmi26-0524-strat-nobg-r1.ipynb  (cell 35, 第 12 行)
+++ casmi26-nobg-r3-agree0.ipynb      (cell 35, 第 12 行)
@@
 AGREE_ON = True
-AGREE_W = 0.5
+AGREE_W = 0.0            # r3 ablation: agreement bonus OFF (was 0.5)
 AGREE_MIN_PRED = -1.0
```

未改动、必须保持不变的同格常量：`AGREE_MIN_PRED = -1.0`、`AGREE_DIRECT_TAU = 0.80`、
`AGREE_VARIANTS = ()`、`AGREE_TOWER = False`。

## 3. 指纹

```
7db422ca4e8dd347027cb54daa8492f221e7d26e6af886355b4ceaaa36591fe8  work/step2/patched/casmi26-0524-strat-nobg-r1.ipynb   (源)
a90426c2e6b031f06a416e3b518ed891291cb1cce27a4e1c2db0122e7f5263d0  kernels/nobg-r3/casmi26-nobg-r3-agree0.ipynb          (产, 926,620 B)
abd6354ff9c8e0fa9e07922c5f8ab77a405b8d949254c22c4a9ad92fd429b53b  kernels/nobg-r3/kernel-metadata.json
```

源件哈希与 `RUN-02` §4 记的 `7db422ca…` 一致——这一轮改的是**同一份实跑代码**，不是另一份同名 notebook。

## 4. 一处坑（留给后人）

首轮构建脚本按"逐字符"遍历 cell 的 `source`，而本 notebook 里**部分 cell 的 `source` 是字符串、
部分是行列表**。按字符遍历时替换数为 0，被断言拦下、未产出文件。正确姿势：先把 `source`
统一成字符串再按行切分。这类错误不会污染产物，但会让"以为改了其实没改"混过去。
