# 有限偏序的三分之一至三分之二猜想 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

用严格偏序和位置置换表示均匀线性扩张。Kislitsyn、Fredman–Linial 的闭区间版。不涉及大规模连通偏序的严格常数改进。

## 进展与差距 · 2026-12-16

Hexagon 的 v1 为 37 页，12 月 15 日版本历史更新为 76 页 v2。Steven Heilman 提交，来源声明注明 Swee Hong Chan 提供策略、GPT Astra 6.3 生成。v2 定理 1 声称覆盖所有有限非全序。若成立即无数学缺口。首页仍要求独立复核数学归约及向证书检查的转译，未重放有限计算。

## 语义与边界

有限严格偏序总有扩张，需复核 Lean 非空性。两点反链给出 1/2。三点仅一对可比时可出现 1/3、2/3，严格界会误删。p x 为位置而非第 x 个元素。

**完整否定**　给出非全序的有限偏序，所有相异有序对的概率都严格落在闭区间外。

## 八小时内可独立检查的成果

复核工作可独立检查均匀计数、非空性或某类偏序的结构分解。解决声明未澄清前不派发。

## 取证与待核

- [1. Olson、Sagan，On the 1/3-2/3 Conjecture，2018-01，导言](https://arxiv.org/abs/1706.04985v2)
- [2. The 1/3–2/3 conjecture by early prefixes and conditional insertion，Hexagon v1，2026-12-14，首页 Status and scope（已更新）](https://hexagonmath.org/pdf/2612.02085v1)
- [3. Steven Heilman 提交，The 1/3–2/3 conjecture by early prefixes and conditional insertion，Hexagon v2，2026-12，76 页，p.1 状态与 p.2 定理 1](https://hexagonmath.org/pdf/2612.02085v2)
- [4. Hexagon 2612.02085v2，来源声明与版本历史，2026-12-16 查阅，CC BY 4.0](https://hexagonmath.org/2612.02085v2)

已有解决或反驳声明，隔离待核，暂不推荐。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
