# 08　Fourier 熵与总影响猜想

[基线总表](README.md) · [英文题面](../../candidates/probability/fourier-entropy-influence/PROBLEM.md) · [Lean 声明](../../candidates/probability/fourier-entropy-influence/Statement.lean) · [初查笔记](../../candidates/probability/fourier-entropy-influence/REVIEW.md) · [类型检查记录](../../candidates/probability/fourier-entropy-influence/candidate.json)

**2026-12-16 · 维护者复核稿**　The Fourier entropy–influence conjecture

目标为 `OpenCandidates.FourierEntropy.statement`。需找到与维度和布尔函数均无关的有限 C，使 H ≤ C·I。

## 题面与 Lean 对照

把 Bool 映到 ±1，`coeff` 除以 2ⁿ，是均匀测度下的特征系数。`mass` 为系数平方。两项都包括空集，其影响贡献为零。`Real.log` 是自然对数，零质量项按零处理。把以比特为单位的熵界转成题面单位时，常数乘 ln 2，影响不变。

**完整反驳**要求对每个 C > 0 都有某个维度和函数使 H > C·I。I=0 的常函数满足 H=0，比较比值时须排除它。

## 已知结果与参照

- **一般估计**　[O’Donnell、Wright、Zhou，第 3 页及定理 1](https://www.cs.cmu.edu/~odonnell/papers/fei.pdf#page=3)给出以 2 为底的 H₂ ≤ (1+log₂ n)I+1 和对称函数界 H₂ ≤ 12.04 I。前者系数依赖 n。该文还说明，若能对所有函数证明统一 C 加与函数无关的 o(n) 误差，便可用独立复制和取极限消去误差。
- **受限函数族**　[González 等 v2，定理 1.3](https://arxiv.org/pdf/2606.00246v2#page=5)覆盖特定分离条件。[Shmalo v1，定理 A](https://arxiv.org/pdf/2610.16069v1#page=2)报告线性阈值函数的二进制常数低于 8.937，换算为题面常数低于 6.195。不能外推到任意布尔函数。
- **常数下界**　[常数表 71a，Vat2026 和 WM2026](https://teorth.github.io/optimizationproblems/constants/71a.html)记录二进制最优常数超过 6.521851167347822397，对应自然对数超过 4.52060。有限下界约束可能的 C，和寻找有限上界是两个方向。
- **索引纠错**　[aiXiv 的解决标记](https://aixiv.online/problems/fourier-entropy-influence-conjecture)指向[平面渗流穿越事件论文](https://arxiv.org/abs/2609.15388v1)。摘要结论针对特定事件，无法支持全称命题已解决的说法。

## 如何比较答卷

记录函数族、测度、常数、误差和对维度的依赖。若论证使用乘积复制，检查函数族是否闭合、常数能否保持以及误差是否一致。Parseval、单个函数或有限维枚举可作校验，不能代替对全体维度的控制。

**边界检查**　常函数和独裁函数的熵都为零，后者影响为 1。二元 AND 的四个质量均为 1/4，H=ln 4，I=1。离线枚举 1 至 3 维全部布尔函数，以精确有理数核对谱质量和及逐位翻转影响。

**下次复核**　核实近期论文覆盖的函数族和对数底。提高最优常数的有限下界仍不能推出该常数无界。
