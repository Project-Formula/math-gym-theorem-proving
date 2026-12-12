# 有序 Bellman 递推的周期极限与严格支撑间隙

令 $\rho=1+\sqrt2$，$p=\log_2\rho$，$q=1/p$，并令
$$
 K(u,v)=\tfrac12(u+v+\sqrt{u^2+6uv+v^2}),\qquad
 A(u,w)=\tfrac12(4u+w+\sqrt{w^2+8uw}).
$$
设 $U_0=W_0=0$，$U_1=W_1=1$。对 $n\ge2$，递推
$$
 U_n=K(U_{\lfloor n/2\rfloor},U_{\lceil n/2\rceil}),\qquad
 W_n=\max_{1\le j<n}A(U_j,W_{n-j}).
$$
定义 $B=\sup_{u>0}\bigl((A(u,1)^q-1)/u^q\bigr)$。证明存在唯一正值、周期为 $1$ 的 Lipschitz 函数 $f$，使得当 $k\to\infty$ 时，$n^p/W_n-f(\log_2 n)$ 在整数区块 $2^k\le n\le2^{k+1}$ 上一致趋于 $0$。

证明存在 $\delta>0$，使对所有相位 $t\in\mathbb R$ 均有 $f(t)\ge B^{-p}+\delta$。证明 $f$ 的最小值 $m$ 与最大值 $M$ 满足 $m<M$，且 $n^p/W_n$ 的子列极限集恰为 $[m,M]$。

## 提交与评分

在 `Task.lean` 中完成唯一主定理的证明。可以添加辅助引理。评分器使用冻结的 `Foundation.lean` 和维护者保存的目标类型，检查提交的声明、内核证明与公理依赖。整题通过得 100 分，否则得 0 分。

在已配置依赖的单题目录运行 `lake build Foundation`，再运行 `lake env lean Task.lean` 检查题面。提交时须填完模板中的 `sorry`，仅可导入 `Foundation` 与固定版本的 Mathlib 模块。
