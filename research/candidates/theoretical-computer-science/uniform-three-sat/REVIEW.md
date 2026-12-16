# 3-SAT 不存在统一多项式时间算法 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

等价于 P ≠ NP。按出现次序重编号后，一元索引总长至多二次增长，短非空子句可重复文字补齐，空子句可映到固定矛盾式。单带模拟只损失多项式。验证合法性可在多项式时间完成。

## 进展与差距 · 2026-12-16

Cook 的完全性结论决定逻辑关系。2026 年 10 月出现固定宽 SAT 次指数算法及形式化声明，Kundu 等 12 月明确按假设分析其后果。即使这些界成立，2^o(n) 不保证输入长度的多项式界。Clay 仍列未解。未把 ETH 或 SETH 作为开放前提。

He 等具体审查了 Du 的多项式 3-SAT 算法声明并指出错误。Majdoddin 研究次指数算法的实际交叉规模，这也没有给出多项式时间保证。

## 语义与边界

机器转移表与 d 先选且全局固定。停机后吸收，故读截止时刻等同于限时停机。空串可满足，分别重复三次的 x₀ 与 ¬x₀ 两子句不可满足。负带格是空白初值，不与格 0 混同。

**完整否定**　给出单台确定机器和统一指数，在所有合法编码上均于截止前或截止时停机并正确判定。

## 八小时内可独立检查的成果

可独立核验编码转换的正确性及长度界、受限机器全规模时间下界或从另一完整模型带代价的归约。只给算法语义而无资源分析不推翻本题。

## 取证与待核

- [1. Stephen Cook，The P versus NP Problem，2006，pp.1–6，图灵机模型及 3-SAT 完全性](https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf)
- [2. OpenAI，Working with academic communities to build scientific understanding，2026-10，The Exponential Time Hypothesis is false 节，研究声明](https://openai.com/index/building-scientific-understanding-with-academic-communities/)
- [3. Kundu、Panolan、Saurabh、Xue、Zehavi，After ETH，2026-12-02，摘要及引言](https://arxiv.org/abs/2612.03668v1)
- [4. Clay Mathematics Institute，P vs NP，状态页，查阅于 2026-12-16](https://www.claymath.org/millennium/p-vs-np/)
- [5. He、Kotler-Berkowitz、Liuson、Nie，A Critique of Du’s A Polynomial-Time Algorithm for 3-SAT，2024-04，摘要](https://arxiv.org/abs/2404.04395v1)
- [6. Majdoddin，Lowered crossover points of Anthropic’s subexponential 3-SAT algorithm，2026-10，摘要](https://arxiv.org/abs/2610.41622v1)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
