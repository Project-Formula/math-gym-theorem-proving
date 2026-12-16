# 对称度量旅行商问题的 4/3 猜想 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

对称度量 TSP 的子回路 LP。可行多面体非空紧致，线性目标取到最小值，故对每个可行点的存在保证等价于对最优值的上界。零距离允许，不作除法。无需输出多项式时间算法。

## 进展与差距 · 2026-12-16

Cook 等 v5 §1 追溯 4/3 下界及猜想，一般极点枚举至 16 点，半整数至 18 点。Song v1 报告一般上界 3/2 − ε，ε > 2.78621 × 10⁻¹⁸，其保证仍未达到 4/3。Li 讨论指定端点的路径。

## 语义与边界

对称双和计边两次，故 3c(T) ≤ 2 ∑ᵢ∑ⱼ cᵢⱼxᵢⱼ。割只从内部向外计一次。单位等边三角形两端原成本均为 3。六点上两个不交三角形满足度约束却违反割。

**完整否定**　给出满足全部条件的同一对成本和权重，使每个闭合巡回都严格超过 4L(x)/3。

## 八小时内可独立检查的成果

可验收有分数解的受限成本族或受限极点族上的舍入保证。整数点连通性和单个巡回的检查不覆盖分数障碍。

## 取证与待核

- [1. Cook、Hougardy、Petrich，Extending Exact Integrality Gap Computations for the Metric TSP，v5，2026，第 1 节](https://arxiv.org/abs/2603.12995v5)
- [2. Song，A Sharper Explicit Bound on the Subtour-LP Integrality Gap for Metric TSP，v1，2026](https://arxiv.org/abs/2609.34600v1)
- [3. Li，The Integrality Gap for Path TSP is 3/2，v1，2026，区分指定端点的路径变体](https://arxiv.org/abs/2612.22861v1)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
