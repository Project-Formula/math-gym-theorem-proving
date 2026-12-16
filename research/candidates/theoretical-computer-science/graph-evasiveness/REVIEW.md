# 单调图性质的查询复杂度 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

Karp 猜想的无向图版本。用递增性质，取输出补覆盖递减情形。查询后计算免费，目标为所有精确确定树的最坏真实路径。二次查询仍是多项式，与 P 对 NP 不等价。

## 进展与差距 · 2026-12-16

Kahn–Saks–Sturtevant 的素数幂及六点情形见 Miller。Angel–Borja 分析 2p 点，Xing 等 p.14 报告十点反例的进一步限制。仍缺所有非素数幂规模的一致结论。

## 语义与边界

n=2 的有边性要查一次。去掉同构不变性时可只查固定一条边。Lean 只约束简单图上的 P，重复查询造成的矛盾分支不能冒充最坏输入。

**完整否定**　给出一个合规非平凡性质和正确树，对每张简单图都严格少于 n(n−1)/2 次查询。

## 八小时内可独立检查的成果

可验收对所有 n 的某个图性质族的精确查询界，或缩小非平凡反例范围的结构约束。平均和随机查询成本不可替代本量词。

## 取证与待核

- [1. Miller，Evasiveness of Graph Properties and Topological Fixed-Point Theorems，2013，导言及 KSS 情形](https://arxiv.org/abs/1306.0110v2)
- [2. Angel、Borja，The Evasiveness Conjecture and Graphs on 2p Vertices，2016，摘要与十点情形](https://arxiv.org/abs/1603.04412v1)
- [3. Xing、Wu、He、Guo、Shi，Agentic Group Evolution For Frontier Scientific Discovery，2026-12-01，p.14](https://arxiv.org/abs/2612.00750v1)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
