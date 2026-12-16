# 04　确定性通信的对数秩猜想

[基线总表](README.md) · [英文题面](../../candidates/theoretical-computer-science/log-rank/PROBLEM.md) · [Lean 声明](../../candidates/theoretical-computer-science/log-rank/Statement.lean) · [初查笔记](../../candidates/theoretical-computer-science/log-rank/REVIEW.md) · [类型检查记录](../../candidates/theoretical-computer-science/log-rank/candidate.json)

**2026-12-16 · 维护者复核稿**　The log-rank conjecture

目标为 `OpenCandidates.LogRank.statement`。需找到统一 C、k，让每个非空 0/1 矩阵都有成本至多 C(1+⌊log₂(r+1)⌋)ᵏ 的协议。

## 题面与 Lean 对照

`Matrix.rank` 在 ℝ 上取值。`Protocol` 每个内部节点只访问一方的索引，历史体现在树的位置。叶输出对双方相同。`cost` 计整树最大深度，允许剪掉不可达分支。A 变成 2A−J 时，非空矩阵的全一矩阵 J 秩为 1，两种秩相差至多 1，带平移的多对数表达式可吸收差异。

**完整反驳**须对任意正 C、k 找到矩阵，使所有正确协议超过该界。给出固定次数的对数幂下界，只能排除相应范围内的 k。

## 已知结果与参照

- **初等对照**　对 r ≥ 1，正确叶的 1 矩形给出秩分解，故 D ≥ ⌈log₂ r⌉。选 r 个基列后，Alice 发送该行在基列的 r 个比特，Bob 恢复目标位并回传，故 D ≤ r+1。零矩阵直接输出 0。
- **一般上界**　[Sudakov 与 Tomon，Matrix discrepancy and the log-rank conjecture，摘要](https://arxiv.org/pdf/2311.18524#page=1)给出 O(√r)。[Song 与 Zhang，2026 年 12 月稿，定理 1.1](https://hexagonmath.org/pdf/2612.01226v1#page=2)报告 O(∛r log⁷(2r))。后者为待复核报告，改善的是渐近指数，未保证在给定小规模上更小。
- **相反方向**　[Song v1，摘要](https://arxiv.org/pdf/2608.01812v1)报告显式矩阵族的 Ω((log r)² / log log r) 下界。它和存在某个固定 k 的猜想相容。

## 如何比较答卷

写出的是上界还是下界，有无矩阵行数或列数依赖，协议是否确定、精确且双向获知答案。单个大单色矩形还需要能在各子问题上递归并控制深度。固定秩矩阵的常数协议需要与一般秩的增长率分开。

**边界检查**　零矩阵和全一矩阵都只需叶。仅左上角为 1 的 2×2 矩阵秩一，双方各需提供一位，深度为 2。离线检查穷举从 1×1 至 3×3 的全部矩阵，精确计算秩和最小协议深度。

**下次复核**　核对 Song 与 Zhang 最新版本及其矩形递归证明。若采用符号矩阵，先核实秩平移和零秩处理。
