# 多数函数与 ACC⁰ 电路 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

标准非一致 MAJ ∉ ACC⁰ 问题。一个固定 m 已是常用定义，重线可用复制节点模拟，多项式规模与常深性保留。MAJ 本身在 P 中，分开的是计算模型，不推出 P ≠ NP。

## 进展与差距 · 2026-12-16

素数幂模的障碍已有经典下界，需同时排除如 6 的混合模。Krishan–Vishwanathan 给出条件性归约。Wesonga 的 d(B+1)=Ω(n) 含提升宽度 B，Osaki–Mori 的 AND 近似上界反驳了相关的两项猜想，均没给出本题的一般分离。

## 语义与边界

m、深度和指数均先于 n。Fin (h+1) 严格降层排除循环，零输入聚合门也占一层。n=2 时目标为 OR。h=0 仍允许直接读位。

**完整否定**　固定同一模数、深度、指数和起点，使每个足够大的输入长度都存在符合限制的正确电路。

## 八小时内可独立检查的成果

可查固定深度混合模的下界，或将电路转为带明确误差、次数的近似对象。只处理单个素数幂须标范围。

## 取证与待核

- [1. Krishan、Vishwanathan，Degree Lower Bounds for Torus Polynomials and MAJORITY vs ACC⁰，2026-07，p.2 猜想 1（Barrington）](https://arxiv.org/abs/2607.12346v1)
- [2. Wesonga，Majority and Torus Polynomials，2026-10，摘要](https://arxiv.org/abs/2610.19174v1)
- [3. Osaki、Mori，Low-Degree Torus Approximations，2026-11，摘要](https://arxiv.org/abs/2611.32163v1)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
