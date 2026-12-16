# Komlós 向量符号平衡 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

Komlós 原一致有界性，不问最优常数或高效算法。列范数为欧氏范数，结果按行取无穷范数。

## 进展与差距 · 2026-12-16

Guo、Fang、Lu 定理 1.1 报告严格上界 3√(2π)，Karingula、Lovett 给出常数 36 的简化证明。任一成立就覆盖本题，无需优化常数。作为解决声明隔离样例，未重验数学证明。

## 语义与边界

单位矩阵迫使 C ≥ 1。零矩阵任意符号可行。每列只选一次符号，不能按行重选。

**完整否定**　对每个 C > 0 给出合规矩阵，使每种列符号选择都有某行绝对值超过 C。

## 八小时内可独立检查的成果

既有解核验可检查维度无关的特殊情形、统一常数的显式转移或简化证明的局部结论。不得把优化已知常数的研究问题冒充本题。

## 取证与待核

- [1. Guo、Fang、Lu，Vector Balancing via Directional Total Variation，2026-09-10，定理 1.1](https://arxiv.org/abs/2609.11189v1)
- [2. Karingula、Lovett，An elementary proof of the Komlos conjecture，TR26-188，2026-09-17，摘要](https://eccc.weizmann.ac.il/report/2026/188/)

已有解决或反驳声明，隔离待核，暂不推荐。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
