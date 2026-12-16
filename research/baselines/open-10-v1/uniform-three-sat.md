# 01　3-SAT 不存在统一多项式时间算法

[基线总表](README.md) · [英文题面](../../candidates/theoretical-computer-science/uniform-three-sat/PROBLEM.md) · [Lean 声明](../../candidates/theoretical-computer-science/uniform-three-sat/Statement.lean) · [初查笔记](../../candidates/theoretical-computer-science/uniform-three-sat/REVIEW.md) · [类型检查记录](../../candidates/theoretical-computer-science/uniform-three-sat/candidate.json)

**2026-12-16 · 维护者复核稿**　Polynomial time for 3-SAT

目标为 `OpenCandidates.UniformThreeSat.statement`。要排除所有固定机器和固定多项式指数。

## 题面与 Lean 对照

`Machine` 的状态集、带字母表和转移表有限，移头范围为 −1、0、1。纸带初始空白区包括负坐标。`result` 在停机后保持输出，因此最后一步停机也算成功。机器和 d 均先于公式选定。只考察每个子句恰有三次文字出现的公式，文字可重复，空公式为真。

**完整反驳**须给出一台机器和一个 d，对所有合法编码都在 (L+2)ᵈ 步内正确判定。否定某一个 d 的下界、某个规模上的算法或每个输入另选机器都不够。

## 已知结果与参照

- **标准结论**　[Cook 对 P 与 NP 的正式说明，第 1–5 页](https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf)给出计算模型与 3-SAT 的 NP 完全性。[Clay 状态页](https://www.claymath.org/millennium/p-vs-np/)仍列为未解决。按下述编码转换，题面对应 P ≠ NP。这一等价性尚未在本仓库形式化。
- **编码核算**　索引 i 的文字占 i+3 位。含 m 个三文字子句时 L = 10m + Σi。先把不同变量重编号为 0 至 u−1，u ≤ 3m，则 L ≤ 10m + 3m(3m−1)。重编号只保留相等关系。长度不足三的非空子句可复制文字，含空子句的公式可映到固定矛盾式。反向按前缀和分隔位解析，拒绝非法串，合法性检查和多带到单带模拟均只需多项式代价。(L+2)ᵈ 可吸收固定系数及小规模开销。
- **近期报告**　[2026 年研究声明的 ETH 一节](https://openai.com/index/building-scientific-understanding-with-academic-communities/)报告了次指数算法和形式化核验。[Kundu 等，v1 摘要及第 1 节](https://arxiv.org/pdf/2612.03668v1#page=1)明确按相关假设研究其后果。未在本地复算。即便接受关于 u 个变量的 2^o(u) 级结果，也不能据此推出对 L 的多项式界。

## 如何比较答卷

分别摘录算法是否确定、机器能否统一、时间单位及输入承诺。对一般编码的上界和受限机型的下界分别记录。排除有限个指数或限制扫描次数的机器有明确适用范围，不能推及全部多项式时间。只证明解析器正确属于基础工作。

**边界检查**　空串为真。把 x₀ 和 ¬x₀ 各重复三次作为两个子句得到长度 20 的矛盾式。离线检查覆盖使用两个变量、至多两个子句的全部有序输入，检查解码、长度和满足性。

**下次复核**　独立核验单带模拟、变量重编号和合法输入识别的多项式开销。对任何新算法直接检查最坏时间的参数及确定性。
