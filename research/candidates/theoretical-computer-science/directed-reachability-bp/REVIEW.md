# 有向可达性的分支程序下界 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

本题排除 STCON ∈ L/poly。多项式规模一般分支程序等价于非一致对数空间，统一 L 可按配置和步数展开。因 STCON 为 NL 完全，肯定答案足以分离 L 和 NL，未给出 P 与 NP 的分离。

## 进展与差距 · 2026-12-16

Savitch 给出 O(log² n) 空间，对应准多项式规模上界。Potechin 的 n^Ω(log n) 下界限于单调交换网络。Edenhofer 的对数工作空间端点另计催化内存。Dinesh 等的新结果限特殊图，均非一般分支程序下界。

## 语义与边界

ReflTransGen 允许零步，但端点相异。n=2 只取决于 0→1。允许任意重复查询和合流，节点表由下标递增唯一确定，无起点的空表不合法。

**完整否定**　固定指数 d 和起点 N，对每个足够大的 n 都存在至多 nᵈ 节点且全输入正确的程序。

## 八小时内可独立检查的成果

可检查特定图族对通用分支程序的下界、明确宽度与长度的模拟、保留查询条件的归约。只看单调证书不覆盖反向分支。

## 取证与待核

- [1. Dinesh、Koroth、Sarma，Characterization and Lower Bounds for Branching Program Size，2017，§1](https://arxiv.org/abs/1604.07200v2)
- [2. Potechin，Bounds on monotone switching networks for directed connectivity，2016，摘要](https://arxiv.org/abs/0911.0664v7)
- [3. Edenhofer，A Space-space Trade-off for Directed st-Connectivity，2026-02，摘要](https://arxiv.org/abs/2602.21088v1)
- [4. Dinesh、Sasidharan，Space Complexity of Reachability in Simple Path Graphs，2026-10，摘要](https://arxiv.org/abs/2610.27879v1)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
