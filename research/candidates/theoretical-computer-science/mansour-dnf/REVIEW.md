# Mansour 的 DNF 频谱集中猜想 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

Lecomte–Tan 第 2 页的固定误差多项式版。s 数项，不数变量出现次数。限制 s ≥ 2 可吸收常数因子，大小一的表示也能按上界二使用。只问存在性，不要求多项式时间找到谱集。不是 P 与 NP 的分离命题。

## 进展与差距 · 2026-12-16

定理 1 给出读次数 k 下 (s/ε)^O(log log k · log(1/ε)) 的集中界，固定 k 有效，但 k 可随 s 增长。还需消除读次数依赖。

Cavalar 等 11 月稿的去随机化向日葵处理特定分布和单调 DNF 结构，不给出任意 DNF 的统一谱项数保证。

## 语义与边界

同项去重不增大小，含冲突文字的项恒假。空析取的谱集中于空集。量词为固定 ε 先选 d，再允许 n、s 和表示变化。

**完整否定**　固定一个 0 < ε < 1，对任意 d 选一组 n、s、DNF，使每个至多 sᵈ 项的谱集之外的质量都超过 ε。

## 八小时内可独立检查的成果

可验收某个读次数无界的 DNF 族的非平凡集中界、或将谱熵界带参数地转移到此题。与全体函数的 FEI 相关，首轮避免二者同选。

## 取证与待核

- [1. Lecomte、Tan，Sharper bounds on the Fourier concentration of DNFs，2021-10，p.2 猜想及定理 1](https://arxiv.org/abs/2109.04525v2)
- [2. ECCC，Mansour’s Conjecture 专题索引，2026-12-16 查阅](https://eccc.weizmann.ac.il/keyword/19682/)
- [3. Cavalar、Fabris、Mukhopadhyay、Srinivasan、Yehudayoff，Derandomized Sunflowers and Radical Lower Bounds，2026-11-17，摘要](https://arxiv.org/abs/2611.23109v1)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
