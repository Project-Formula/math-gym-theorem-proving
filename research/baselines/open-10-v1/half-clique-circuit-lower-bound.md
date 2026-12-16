# 02　半数顶点 CLIQUE 的一般布尔电路下界

[基线总表](README.md) · [英文题面](../../candidates/theoretical-computer-science/half-clique-circuit-lower-bound/PROBLEM.md) · [Lean 声明](../../candidates/theoretical-computer-science/half-clique-circuit-lower-bound/Statement.lean) · [初查笔记](../../candidates/theoretical-computer-science/half-clique-circuit-lower-bound/REVIEW.md) · [类型检查记录](../../candidates/theoretical-computer-science/half-clique-circuit-lower-bound/candidate.json)

**2026-12-16 · 维护者复核稿**　A circuit lower bound for half-clique

目标为 `OpenCandidates.HalfClique.statement`。要在任意起点之后找到一个规模，使该规模的所有 nᵈ 大小电路均失败。

## 题面与 Lean 对照

`Edge` 仅含 i < j。先前节点可多次复用，输入、常数、NOT、二元 AND 和 OR 均计节点。`computes` 允许每张图选一张赋值表，但按节点顺序归纳即可得该表唯一。团大小取 ⌊n/2⌋，较大的团包含所需子团。

**完整反驳**是存在 d、N，使每个 n ≥ max(4,N) 都有一个至多 nᵈ 个节点且对所有图正确的电路。电路可以随 n 变化。正命题对应 NP ⊈ P/poly，蕴含 P ≠ NP。依据是 [Cook 第 4–5、8 页](https://www.claymath.org/wp-content/uploads/2022/06/pvsnp.pdf)的标准关系及半数团归约。对 m 点 k-团问题，1 ≤ k ≤ m，添 m 个互连且连通全部原点的新点，再添 2k 个孤点，门槛成为 m+k，恰好需要原图中至少 k 个团点。

## 已知结果与参照

- **直接下界**　设 M = n(n−1)/2。任一边均能放进一个恰含 ⌊n/2⌋ 个点的团，余点孤立。删除该边会翻转答案。因此全部 M 个输入都要读。输出的祖先子图连通，去掉不用的节点后，若有 s 个源、b 个二元门和 u 个一元门，则 2b+u ≥ s+b+u−1，故总节点至少 2M−1。这是输入位数的线性界。
- **受限模型**　[Andrades v1，定理 1.1](https://arxiv.org/pdf/2611.41792v1#page=2)直接针对向下取整版本，在至多 ½ log₂ n − log₂ log₂ n − ω(1) 个 NOT 时给出超多项式下界。[Kardeş v1，定理 1.2(ii)](https://arxiv.org/pdf/2612.00464v1#page=3)给出向上取整版多项式规模电路所需的 log₂ m − (4+ε) log₂ log₂ m 个 NOT，ε 为任意固定正数，m 充分大。
- **取整转换**　偶数 n 两版相同。奇数 n ≥ 5 时，向下取整电路在最后一个点孤立的限制下计算 m=n−1 个点的向上取整版本。固定边输入不增 NOT，规模只差多项式换元。比较这条推论时用 m 计界。在同一奇数阶上直接替换阈值会改变函数。

## 如何比较答卷

同时写明规模、深度、NOT 预算、共享和输入位数。进一步推广受限门种有独立价值，仍需解释如何解除限制。固定团大小、公式树或不同显式函数的界不能直接套用。

**边界检查**　n=4、5 时为全部边的 OR，2M−1 可达到。n=6 时检测三角形。离线核对 n=4 至 10 的逐边敏感性及奇数阶限制的实例。

**下次复核**　核对引用论文的门基、按节点计费和常数代入，并审核奇偶规模转换。不要把作者附注中尚待公开的更强界当作定理。
