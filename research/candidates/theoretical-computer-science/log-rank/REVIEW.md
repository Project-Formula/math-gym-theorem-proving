# 确定性通信的对数秩猜想 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

Lovász–Saks 猜想的 0/1 实秩版本。加一和取整吸收小秩例外。协议节点可依赖此前历史，但局部计算免费。与 P 对 NP 没有直接分离蕴涵。

## 进展与差距 · 2026-12-16

2026 年 8 月 Song 引述 O(√r) 一般界。12 月 11 日 Song、Zhang 报告 O(r^(1/3) log⁷(2r))，尚未独立核对。对任何固定正幂仍有多对数差距。

## 语义与边界

零矩阵 r=0，b=1，常叶足够。秩一的单个 1 矩形可用两位通信。统一常数先于两维大小。未到达分支可以裁掉。

**完整否定**　对任何正整数 C、k 给出非空矩阵，使每棵正确协议树的成本都超过 C bᵏ。

## 八小时内可独立检查的成果

可验收从矩形结构到确定协议的显式深度界，或对有无限多不同秩的结构族给出多对数界。局部秩用实数域。

## 取证与待核

- [1. Zhao Song，Alphabet-Preserving Lifting for the Log-Rank Conjecture，2026-08，p.1，Lovász–Saks 表述和一般界](https://arxiv.org/abs/2608.01812v1)
- [2. Song、Zhang，Communication is Bounded by Cubic Root of Rank，2026-12-11，摘要](https://aixiv.online/abs/2612.03878)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
