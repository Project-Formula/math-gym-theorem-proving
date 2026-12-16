# 半数顶点 CLIQUE 的一般布尔电路下界 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

非一致、可共享、扇入二、任意 NOT。顶点数与边位数多项式相关。半数团为 NP 完全问题。从 1 ≤ k ≤ m 的 CLIQUE 出发，先添 m 个彼此相邻且连接全部原顶点的新点，再添 2k 个孤立点，得到 2(m+k) 点。大小 m+k 的团必用至少 k 个原顶点，原图中的 k 团也可扩充到该大小。对同一输入长度，归约结果长度可能不同，但只需为多项式范围内的每种输出长度并列模拟并选取对应输出。故本题等价于 NP ⊈ P/poly，足以推出 P ≠ NP，逆推未知。

## 进展与差距 · 2026-12-16

Andrades 定理 1.1 对向下取整给出多项式规模所需 NOT 数至少 (log₂ n)/2 − log₂ log₂ n − O(1)。Kardeş §1、§4 对向上取整给出 log₂ n − (4+ε) log₂ log₂ n 级下界。奇数规模不可直接混用。这里 ε 是任意固定正数。这些是门种预算约束，仍缺不限否定的一般超多项式界。

Mishra、Santhanam 的一般 B₂ 电路 4ℓ − O(log ℓ) 下界中，ℓ 为输入位数，函数是 P 中另一显式函数。不应移植成半数团的超线性界。

## 语义与边界

∀ d,N ∃ n ≥ max(4,N)，同一 n 排除全部规模 ≤ nᵈ 的电路。按前驱序唯一确定求值表。n=4,5 是边位 OR，n=6 为三角形。常数节点计费，零节点没有输出。

**完整否定**　存在 d 和 N，所有 n ≥ max(4,N) 都有至多 nᵈ 节点、对所有该阶输入正确的电路。允许各阶分别选择。

## 八小时内可独立检查的成果

可验收对全部规模有效的下界或保留规模参数和门种的归约。公式树、单调电路和固定 k 的结果都要标出限制。

## 取证与待核

- [1. Stephen Cook，The P versus NP Problem，2006，pp.4–5 及 p.8，NP 完全性与非一致电路](https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf)
- [2. Andrades，Circuit complexity of CLIQUE with a logarithmic negation budget，v1，2026，第 1–2 页、定理 1.1](https://arxiv.org/abs/2611.41792v1)
- [3. Kardeş，Nearly Optimal Negation Bounds for Monotone Boolean Functions，v1，2026](https://arxiv.org/abs/2612.00464v1)
- [4. Mishra、Santhanam，An Explicit 4n-O(log(n)) Size Lower Bound against General Boolean Circuits，ECCC TR26-260，修订 1，2026-11-03](https://eccc.weizmann.ac.il/report/2026/260/)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
