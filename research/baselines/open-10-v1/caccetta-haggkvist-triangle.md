# 05　Caccetta–Häggkvist 猜想的有向三角形情形

[基线总表](README.md) · [英文题面](../../candidates/combinatorics/caccetta-haggkvist-triangle/PROBLEM.md) · [Lean 声明](../../candidates/combinatorics/caccetta-haggkvist-triangle/Statement.lean) · [初查笔记](../../candidates/combinatorics/caccetta-haggkvist-triangle/REVIEW.md) · [类型检查记录](../../candidates/combinatorics/caccetta-haggkvist-triangle/candidate.json)

**2026-12-16 · 维护者复核稿**　The Caccetta–Häggkvist conjecture for directed triangles

目标为 `OpenCandidates.DirectedTriangle.statement`。需在每个非空定向图上，仅由 3δ⁺ ≥ n 推出有向三角形。

## 题面与 Lean 对照

对任意 u、v，若 u→v 则 v→u 为假。令 u=v 即排除自环，两点间可以没有弧。`outDegree` 只计出弧。条件 n ≤ 3d⁺(v) 等价于 d⁺(v) ≥ ⌈n/3⌉。结论要求三个互异顶点按同一方向成环。

**完整反驳**是一张满足以上全部条件且没有有向三角形的图。允许双向弧、改用平均出度、把门槛降至 ⌊n/3⌋ 都会改变问题。

## 已知结果与参照

- **尖锐性**　取 n=3q+1，顶点模 n，每点连向前方 1 到 q 步。三条弧的步长之和至多 3q，不能绕回。故一般充分常数不可能严格低于 1/3。这一族没有达到题设门槛。
- **经典一般界**　[Hladký、Král’、Norin，定理 1.2](https://arxiv.org/pdf/0908.2791v4#page=1)给出最小出度至少 0.3465n 时的结论。
- **新证书报告**　[Xiang v1，定理 1.1、1.2 及推论 1.3](https://hexagonmath.org/pdf/2612.00396v1#page=2)分别调用 CKLS 与 CSS 的反馈弧集结果，报告 677/2000 和 3387/10000 两个充分常数。前一个距 1/3 还差 31/6000。证书未在此重放。
- **舍入影响**　按 677/2000 计算，n ≡ 1 (mod 3) 且 n ≤ 127 或 n ≡ 2 (mod 3) 且 n ≤ 62 时，题设整数门槛已蕴含该报告的门槛。正的 3 倍数不享有这一舍入余量。这里只核算不等式。

## 如何比较答卷

统一写成最小出度的充分常数，数值越小越强。若还要求最小入度、正则性或限制缺边数，须单独列图族。仅处理充分大规模时，可检查能否把任一小反例各顶点等倍扩成独立集，保留弧方向与相对出度，并排除新三角形。

**边界检查**　三点有向圈恰好达标，四点单向圈不达标。离线穷举 n=1 至 5 的全部定向图，并用整数比较复核两个剩余类的截止值。

**下次复核**　复核 0.3385 报告所依赖的反馈弧集定理与有理证书。若只使用较弱前提，请匹配对应阈值。
