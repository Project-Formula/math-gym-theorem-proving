# 从 3-SAT 到最小电路规模的多对一归约 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

对明列全表、固定基、所有节点计费的 MCSP 问确定性 Karp 归约。因可枚举全表验证电路且 s 一元给出，目标在 NP，肯定答案即此版本 NP 完全。P = NP 可直接解源问题并输出固定是或否实例，故否定足以推出 P ≠ NP。肯定不等于分离。

## 进展与差距 · 2026-12-16

Allender 等区分 MCSP 与 MKTP。Goldberg 等 TR26-091 给出带假设的隐式间隙问题结果。随机、部分表、隐式采样和非多对一归约均缺本题的精确条件。计费基的改变未必保持精确阈值下的困难性，冻结前需特别复核。

## 语义与边界

输出顺序由递归在最前补位给出。n=0 的任一表在 s=1 可实现，s=0 不可。每步最多写出一位，不能以描述器替代指数长全表。停机后吸收，存在的输出必须逐位匹配。

**完整否定**　对每台机器和每个指数，都有合法源式使其超时、输出不合法或答案不保持。只反驳一类归约不够。

## 八小时内可独立检查的成果

可核验复杂度保持的归约片段、特定函数类的最小规模精确公式、受限归约无法满足的输出性质。必须计入完整写表开销。

## 取证与待核

- [1. Allender、Grochow、van Melkebeek、Moore、Morgan，Minimum Circuit Size, Graph Isomorphism, and Related Problems，2017，摘要](https://arxiv.org/abs/1710.09806v1)
- [2. Goldberg、Juvekar、Kabanets，Non-Levin NP-Hardness of Implicit MCSP and PAC Learning under Few Assumptions，TR26-091，2026-06-04，摘要及引言 p.3](https://eccc.weizmann.ac.il/report/2026/091/)
- [3. Minimum Circuit Size Problem，问题定义和状态，查阅于 2026-12-16](https://mcsp.work/index.html)
- [4. Stephen Cook，The P versus NP Problem，2006，pp.1–6，图灵机模型及 3-SAT 完全性](https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
