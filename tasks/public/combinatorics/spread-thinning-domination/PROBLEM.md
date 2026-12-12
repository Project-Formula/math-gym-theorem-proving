# 独立稀释后的随机支配

本题取自 Xuan Fang、Tianyu Wang 的研究结果 *A Note on a Result of Chen Li: the Thinning Problem via the Kernel Method*，arXiv:2609.18458v2，定理 1.2（第 2 页）。随机支配采用论文式 (1.2) 的上升事件刻画，形式目标以 `Task.lean` 为准。

在有限布尔立方体 `Cube n = Fin n → Bool` 上，`ν` 是概率律，`μ_s` 是各坐标独立以概率 `s` 取 `true` 的乘积律。若每个坐标集 `I` 都满足

\[
\Pr_{J\sim\nu}(I\subseteq J)\le q^{|I|},
\]

则称 `ν` 为 `q`-spread。取独立于 `J` 的乘积律掩码 `X_t`，稀释结果为逐坐标交集 `J ∩ X_t`。

给定 `0 < t,q,p < 1`，并假设

\[
tq(1-p)\le p(1-t),
\]

证明：对每个上升事件 `U`，均有

\[
\Pr(J\cap X_t\in U)\le\mu_p(U).
\]

`Foundation.lean` 以有限实数质量、有限乘积与有限和定义上述对象。目标对所有自然数 `n` 成立；`n = 0` 是空立方体的平凡扩展。

评分：完整证明唯一主结论 `Task.domination_after_thinning` 得 100 分，否则得 0 分。难度尚未通过模型试跑校准。

来源：[arXiv:2609.18458v2](https://arxiv.org/abs/2609.18458v2)。
