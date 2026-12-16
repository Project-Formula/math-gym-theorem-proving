# 经典 Frege 系统的证明规模 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

固定经典 Hilbert 演算的 Frege 下界。换标准有限完备 Frege 基只有多项式模拟代价。NP ≠ coNP 会排除所有多项式有界证明系统，因而推出此题。单独下界不排除别的短证明系统，不能据此宣称 P ≠ NP。

## 进展与差距 · 2026-12-16

Cook–Reckhow 提出常规证明系统的多项式有界性问题。Xing 等 p.14 的总结仍停在二次下界和若干族的多项式证明。定深或树形下界不能排除这里无限深、可重用行的证明。

Uezato、Sonoda 报告 3-CNF 的普通 Frege 次指数反驳上界。Xiao 12 月 14 日报告的指数型下界针对固定深度、固定素数模门。前者容许超多项式，后者不能去掉深度限制。

## 语义与边界

列表逆序存储，表头是结论，尾部才是可用行。无变量名位长计费，有限证明可统一重编号。第一公理取两个变量的实例有 5 个节点，一行即可。A → A 为重言式，单变量不是。

**完整否定**　给出统一指数 d，每个重言式都有总符号数不超过 (大小 + 2)ᵈ 的合法推导。

## 八小时内可独立检查的成果

可独立验收带真实符号总数的证明族下界、控制复制代价的演算模拟。只算行数或把公式树内共享免费会改变问题。

## 取证与待核

- [1. Cook、Reckhow，The Relative Efficiency of Propositional Proof Systems，1979，§§1–2，一般系统与 Frege 系统](https://www.cs.toronto.edu/~sacook/homepage/cook_reckhow.pdf)
- [2. Xing、Wu、He、Guo、Shi，Agentic Group Evolution For Frontier Scientific Discovery，2026-12-01，p.14](https://arxiv.org/abs/2612.00750v1)
- [3. Alekseev 等，Hard Instances for Strong Semantic Proof Systems，TR26-316，2026-11，受限模型](https://eccc.weizmann.ac.il/report/2026/316/)
- [4. Uezato、Sonoda，Uniform Subexponential TC⁰-Frege Refutations of CNFs，2026-12-03，摘要应用 1](https://arxiv.org/abs/2612.06123v1)
- [5. Xiao，Exponential Lower Bounds for AC⁰［p］-Frege on Tseitin Formulas，2026-12-14，摘要](https://arxiv.org/abs/2612.22450v1)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
