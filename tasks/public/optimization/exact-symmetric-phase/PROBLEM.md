# 对称递推的精确周期律与全部聚点

设 $K(x,y)=(x+y+\sqrt{x^2+6xy+y^2})/2$，令 $U_0=0,U_1=1$，对 $n\ge2$ 置 $U_n=K(U_{\lfloor n/2\rfloor},U_{\lceil n/2\rceil})$。记 $p=\log_2(1+\sqrt2)$。

证明存在唯一的正值、周期为 $1$ 的 Lipschitz 函数 $f:\mathbb R\to\mathbb R$，使 $U_n=n^p f(\log_2 n)$ 对所有 $n\ge1$ 成立。证明 $f$ 在 $0$ 处达到最大值。

令 $g(t)=1/(2f(t))$。证明存在 $0<a<b$，使 $g(\mathbb R)=[a,b]$，且 $n^p/(2U_n-1)$ 在 $n\to\infty$ 时的所有子列极限恰好组成 $g(\mathbb R)$。

## 提交与评分

在 `Task.lean` 中完成唯一主定理的证明。可以添加辅助引理。评分器使用冻结的 `Foundation.lean` 和维护者保存的目标类型，检查提交的声明、内核证明与公理依赖。整题通过得 100 分，否则得 0 分。

在已配置依赖的单题目录运行 `lake build Foundation`，再运行 `lake env lean Task.lean` 检查题面。提交时须填完模板中的 `sorry`，仅可导入 `Foundation` 与固定版本的 Mathlib 模块。
