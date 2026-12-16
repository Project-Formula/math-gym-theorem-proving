# 线性阈值函数的 BKS 低阶 Fourier 权重猜想 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

原始备注 3.7 讨论加权多数的极值。此处依据 Fang、Wang 式 (1) 取仿射阈值版的普遍下界方向。奇数多数函数的极限给出反方向。与 [Solved 15](../../../../tasks/public/probability/ltf-low-degree-fourier-weight/PROBLEM.md) 同对象、同零点约定和同常数项，旧阈值较弱，建议只作备选，不能把两者计成两种研究方向。

## 进展与差距 · 2026-12-16

Fang、Wang v2 式 (1) 与定理 4 区分 2/π ≈ 0.636620 和已给出的 0.7423² = 0.55100929。后者恰为旧题。前者要求任意仿射阈值，包括偏置。

## 语义与边界

均匀和分母为 2ⁿ。n=0 权重为 1，全零系数按正号也为 1。删常数项会给出伪反例。三元多数为 3/4。

**完整否定**　给出一组有限维的实权重和偏置，含常数项的低阶权重严格小于 2/π。

## 八小时内可独立检查的成果

可单独验收某族所有维度的一致下界，或全体函数上有定量增益的弱界。重现旧常数只记形式化，不称新界。

## 取证与待核

- [1. Benjamini、Kalai、Schramm，Noise Sensitivity of Boolean Functions and Applications to Percolation，v2，2000，p.27 备注 3.7](https://arxiv.org/abs/math/9811157v2)
- [2. Fang、Wang，A Two-regime Khintchine Inequality and an Improved Bound on the Degree-1 Fourier Weight for Linear Threshold Functions，v2，2026，第 2 页式 (1) 及定理 4](https://arxiv.org/abs/2608.27908v2)
- [3. De、Diakonikolas、Servedio，A robust Khintchine inequality，v2，2013，BKS 常数](https://arxiv.org/abs/1207.2229v2)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
