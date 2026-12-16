# 03　单调图性质的查询复杂度

[基线总表](README.md) · [英文题面](../../candidates/theoretical-computer-science/graph-evasiveness/PROBLEM.md) · [Lean 声明](../../candidates/theoretical-computer-science/graph-evasiveness/Statement.lean) · [初查笔记](../../candidates/theoretical-computer-science/graph-evasiveness/REVIEW.md) · [类型检查记录](../../candidates/theoretical-computer-science/graph-evasiveness/candidate.json)

**2026-12-16 · 维护者复核稿**　Evasiveness of monotone graph properties

目标为 `OpenCandidates.GraphEvasiveness.statement`。需对每一种非平凡、同构不变、单调递增性质及每棵正确树给出真实最坏输入。

## 题面与 Lean 对照

`simple` 要求无自环且对称，性质只在简单图上受约束。`Tree.query` 可以重复查边，`run` 在同一张图上执行并累计步数。题面为存在实际输入使查询次数至少 M = n(n−1)/2，树上互相矛盾的分支不算。

**完整反驳**只需某个 n 和一个满足所有约束的性质，附上对每张图均正确且最多查询 M−1 次的决策树。平均、随机化、量子和承诺输入复杂度用的是不同合同。

## 已知结果与参照

- **一般规模**　[Scheidweiler 与 Triesch，SIAM J. Discrete Math. 2013，摘要](https://epubs.siam.org/doi/10.1137/120888703)给出 n²/3 − o(n²)，即渐近至少约三分之二的边。要和精确的 M 对比。即便得到 M−1 的一般下界，仍缺最后一次查询。
- **已覆盖的规模**　[Miller，第 1 章定理 1.3](https://arxiv.org/pdf/1306.0110v2#page=15)整理了 Kahn、Saks 和 Sturtevant 的素数幂结果。结合六点情形已覆盖 2 至 9 点。[Angel 与 Borja，摘要及十点分析](https://arxiv.org/pdf/1603.04412v1)研究了 2p 点和十点反例约束。
- **待独立核验**　[Xing 等 v1，第 14 页](https://arxiv.org/pdf/2612.00750v1#page=14)报告进一步排除十点情形的四类候选，原文仍留下一类。筛选反例类型不等于排除全部反例。

## 如何比较答卷

记录可处理的顶点数集合、性质族及保证的查询数。证明某一无限性质族在每个 n 都精确，需要与对任意性质给出的统一下界并列看待。对某个性质证明每条边都有影响，只保证各边分别存在敏感输入。要证最坏路径还要把查询放到同一个可行输入上。

**边界检查**　“至少有一条边”在空图上必须查遍全部边。只查询固定边的性质不满足同构不变性。离线检查枚举 n=2、3、4 的同构类、所有非平凡递增性质及最优确定查询深度，不使用随机抽样。

**下次复核**　复核十点情形的最新限制，特别检查文献是否采用单调递减约定。比较前应统一取补或取反的方向。
