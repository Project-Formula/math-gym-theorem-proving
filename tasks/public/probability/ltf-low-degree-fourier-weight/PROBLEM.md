# Boolean 线性阈值函数的低阶 Fourier 权重

设 n 为任意自然数，输入为 n 个相互独立的均匀随机符号。一个实值函数 f 是 Boolean 线性阈值函数，是指存在实数阈值系数 w₀ 和实数向量 w，使

    f(x) = sign₊(w₀ + ∑ᵢ wᵢ xᵢ),

其中 sign₊(t) 在 t≥0 时取 +1，在 t<0 时取 −1；零点按 +1 处理。对每个坐标集 S，以均匀平均定义 Fourier 系数

    f̂(S) = E[f(x) ∏ᵢ∈S xᵢ].

证明对所有这样的 f，

    f̂(∅)² + ∑ᵢ f̂({i})² ≥ (7423/10000)².

常数项包含在计分目标中，阈值和零点没有额外限制。Definitions/Foundation 的固定定义封装在公开 Foundation.lean 中；形式目标以 Task.lean 为准。n=0 包含常数函数的平凡情形。

本题只有一个主结论 Task.low_degree_fourier_weight_bound，完整证明得100分，否则得0分。未进行模型难度试跑，难度尚未校准。

来源：Xuan Fang、Tianyu Wang，A Two-regime Khintchine Inequality and an Improved Bound on the Degree-1 Fourier Weight for Linear Threshold Functions，[arXiv:2608.27908v2](https://arxiv.org/abs/2608.27908v2)，Theorem 4，式(22)，第11页。该目标覆盖所有仿射 Boolean LTF，而非增加正则性条件后的子类。
