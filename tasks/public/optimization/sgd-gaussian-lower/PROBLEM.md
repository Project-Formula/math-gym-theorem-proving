# 高斯梯度观测下的全时域优化下界

给定 $\mu,\sigma>0$ 和 $0<\alpha<1$。目标为未知中心的二次函数 $f_\theta(x)=\mu(x-\theta)^2/2$，其中 $\theta\in[0,1]$。在查询点 $x$ 可观察到 $\mu x-Y$，各次 $Y$ 独立同分布于 $N(\mu\theta,\sigma^2)$。令 $A_n$ 是前 $n$ 个样本的任意 Borel 可测实值函数。整族估计规则对所有 $\theta$ 相同。

设确定性序列 $\varepsilon(n)\ge0$ 具有下列性质。对每个 $\theta\in[0,1]$、每个有限时域 $N$，以至少 $1-\alpha$ 的概率，对所有 $1\le n\le N$ 同时有
$$
\frac{\mu}{2}\bigl(A_n(Y_1,\ldots,Y_n)-\theta\bigr)^2\le\varepsilon(n).
$$
证明存在通用常数 $c>0$，使任意满足上述假设的 $\mu,\sigma,\alpha,A,\varepsilon$ 均有无穷多个整数 $n\ge3$ 满足
$$
\varepsilon(n)\ge c\,\frac{\sigma^2(1-\alpha)}{\mu}
                    \frac{\log\log n}{n}.
$$
序列 $\varepsilon$ 可以非单调。允许合格时刻依赖实例。

## 提交与评分

在 `Task.lean` 中完成唯一主定理的证明。可以添加辅助引理。评分器使用冻结的 `Foundation.lean` 和维护者保存的目标类型，检查提交的声明、内核证明与公理依赖。整题通过得 100 分，否则得 0 分。

在已配置依赖的单题目录运行 `lake build Foundation`，再运行 `lake env lean Task.lean` 检查题面。提交时须填完模板中的 `sorry`，仅可导入 `Foundation` 与固定版本的 Mathlib 模块。
