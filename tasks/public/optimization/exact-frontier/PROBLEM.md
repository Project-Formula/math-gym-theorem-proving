# 随机梯度下降末次迭代的时间一致收敛边界

固定 $L>0$。设 $h$ 是定义在正整数上的正值函数，最终单调不减，且 $h(n)/\sqrt n\to0$。证明以下两条等价。

1. 存在一个仅依赖 $h,L$ 的确定性非负无穷步长序列 $\eta$。对于任意 $R,\sigma>0$ 及 $\alpha\in(0,1)$，均存在有限常数 $C=C(h,L,R,\sigma,\alpha)>0$，使下面的保证对所有可分实 Hilbert 空间和所有满足条件的随机梯度下降过程成立。同一个 $C$ 须适用于所有时刻。
2. 级数 $\sum_{j=1}^\infty h(2^j)^{-2}$ 收敛。

第一条中的目标函数 $f$ 凸、可微且梯度为 $L$-Lipschitz。存在极小点 $x^*$，满足 $\|X_0-x^*\|\le R$，其中 $X_0$ 是确定性的。设 $(\mathcal F_t)$ 是过滤，$X_t$ 对 $\mathcal F_t$ 可测，$Z_t$ 对 $\mathcal F_{t+1}$ 可测，且几乎处处有

$$\mathbb E[Z_t\mid\mathcal F_t]=0,\qquad \mathbb E[\exp(\|Z_t\|^2/\sigma^2)\mid\mathcal F_t]\le e.$$

迭代为 $X_{t+1}=X_t-\eta_t(\nabla f(X_t)+Z_t)$。要求的保证是

$$\mathbb P\!\left(\forall n\ge1,\quad f(X_n)-f(x^*)\le C\min\{1,h(n)/\sqrt n\}\right)\ge1-\alpha.$$

## 提交与评分

在 `Task.lean` 中完成唯一主定理的证明。可以添加辅助引理。评分器使用冻结的 `Foundation.lean` 和维护者保存的目标类型，检查提交的声明、内核证明与公理依赖。整题通过得 100 分，否则得 0 分。

在已配置依赖的单题目录运行 `lake build Foundation`，再运行 `lake env lean Task.lean` 检查题面。提交时须填完模板中的 `sorry`，仅可导入 `Foundation` 与固定版本的 Mathlib 模块。
