# CNF 不可满足性的短证书 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

等价于 NP ≠ coNP，蕴涵 P ≠ NP，反向未知。CNF-UNSAT 为 coNP 完全语言，改用自定界的一元编号可先压缩变量名。由 Cook–Reckhow 的一般证明系统问题改写为有时钟的证书关系，允许机器在被拒证书上不停机，外层截时可实现为多项式验证器。

## 进展与差距 · 2026-12-16

Cook–Reckhow 命题 1.1、1.4 区分所有证明系统与某固定系统。Alekseev 等 11 月稿研究限定语义系统及深实例。受限系统下界不排除其他验证器。固定宽计数算法的次指数上界也不足以提供多项式证书。

Uezato、Sonoda 给出定宽 CNF 的次指数反驳，Xiao 的下界针对固定深度 AC⁰[p]-Frege。两者都不决定任意多项式时间验证器的证书界。

## 语义与边界

量词包含单一机器、时间指数、长度指数和逐式可变的证书。空公式及只含空子句的公式分别编码为空串和单个 0，答案相反。若把证书放在全称量词下会丢失非确定性。

**完整否定**　给出一台机器和两个统一指数，所有不可满足式都存在限长、及时接受的证书，所有可满足式都没有。

## 八小时内可独立检查的成果

可检查某证明系统转为本关系的双向正确性和多项式开销，或定量的受限反驳长度下界。完整反向需同一验证器兼有可靠性和完备性。

## 取证与待核

- [1. Cook、Reckhow，The Relative Efficiency of Propositional Proof Systems，1979，命题 1.1、1.4](https://www.cs.toronto.edu/~sacook/homepage/cook_reckhow.pdf)
- [2. Stephen Cook，The P versus NP Problem，2006，pp.1–6，图灵机模型及 3-SAT 完全性](https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf)
- [3. Alekseev 等，Hard Instances for Strong Semantic Proof Systems，ECCC TR26-316，2026-11-10，摘要](https://eccc.weizmann.ac.il/report/2026/316/)
- [4. OpenAI，Working with academic communities to build scientific understanding，2026-10，The Exponential Time Hypothesis is false 节，研究声明](https://openai.com/index/building-scientific-understanding-with-academic-communities/)
- [5. Uezato、Sonoda，Uniform Subexponential TC⁰-Frege Refutations of CNFs，2026-12-03，摘要应用 1](https://arxiv.org/abs/2612.06123v1)
- [6. Xiao，Exponential Lower Bounds for AC⁰［p］-Frege on Tseitin Formulas，2026-12-14，摘要](https://arxiv.org/abs/2612.22450v1)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
