# 分数覆盖的常数倍整数舍入

设 `X` 为有限非空集，`F` 为 `X` 的非空子集组成的一个非空族，取 `0 < r ≤ 1`。
假设存在以所有 `S ⊆ X` 为指标的非负实数权重 `λ(S)`，满足

\[
\sum_{S\subseteq H}\lambda(S)\ge 1\quad(H\in F),\qquad
\sum_{S\subseteq X}\lambda(S)r^{|S|}\le\frac12.
\]

权重可包含空集项，没有额外的权重上界或集合大小限制。令 `C = 25 · 512^4`。
证明存在集合族 `G ⊆ 2^X`，使每个 `H ∈ F` 都包含某个 `S ∈ G`，并且

\[
\sum_{S\in G}(r/C)^{|S|}\le\frac12.
\]

公开定义见 `Foundation.lean`。唯一计分目标是 `Task.constant_rounding`；完整证明得 100 分，否则得 0 分。难度尚未通过模型试跑校准。

来源：Xuan Fang，*AI's Proof of the Equivalence between Integral and Fractional Expectation Thresholds*，2026 年 10 月 18 日，Theorem 1.1，第 2 页。原始研究证明见 [OpenAI 的固定版本论文](https://github.com/openai/math/blob/4eaee87548250b2682affda7d05d947c05554bae/preprints/Integral-and-fractional-expectation-thresholds-are-equivalent-September-23-2026/paper.pdf)。
