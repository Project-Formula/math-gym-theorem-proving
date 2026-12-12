# 四点重排的完整等号判据

给定 $0\le a\le b\le c\le d$，定义
$$
 K(x,y)=\frac{x+y+\sqrt{x^2+6xy+y^2}}2,\qquad
 Z_{ab|cd}=K(K(a,b),K(c,d)).
$$
证明 $Z_{ab|cd}\le Z_{ac|bd}\le Z_{ad|bc}$，并同时刻画两个等号。第一个等号成立当且仅当 $b=c$ 或 $ad=bc$，第二个等号成立当且仅当 $a=b$ 或 $c=d$。允许 $a=0$ 和相邻变量相等。

## 提交与评分

在 `Task.lean` 中完成唯一主定理的证明。可以添加辅助引理。评分器使用冻结的 `Foundation.lean` 和维护者保存的目标类型，检查提交的声明、内核证明与公理依赖。整题通过得 100 分，否则得 0 分。

在已配置依赖的单题目录运行 `lake build Foundation`，再运行 `lake env lean Task.lean` 检查题面。提交时须填完模板中的 `sorry`，仅可导入 `Foundation` 与固定版本的 Mathlib 模块。
