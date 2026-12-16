# 孤独跑者的同步距离下界 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

整数版极大极小问题，与 Sungkawichai、Trakulthongchai 猜想 1.2 对齐。相对静止者另有 k 个速度，总人数为 k+1。符号翻转不改变距离，重复速度只放宽所需界。

## 进展与差距 · 2026-12-16

Sungkawichai 等 v3 定理 1.3 覆盖 k ≤ 12，Allikvere v2 报告总人数 14、15。Hu、Jing 对 k ≥ 2 个互异正整数给出 (1+c)/(2k) 的一般保证，其中 c 为绝对正常数。Peng 12 月稿覆盖充分大 k 下互异正速度上限 (2+ε)k 的情形。12 月 15 日的优先权短注另有素数和区间限制。仍缺任意 k、无限制速度。

## 语义与边界

对全部整数 z 的不等式恰为最近距离下界，同一个 t 必须在 i 前。k=1、速度 1 时 t=1/2 取等。允许零速度则立即失败。

**完整否定**　给出一组合法速度，使每个实数时刻都存在某个速度及某个整数，距离严格小于 1/(k+1)。

## 八小时内可独立检查的成果

可验收按速度整除结构划分的无穷族、对所有速度成立的统一弱界，或把连续最优化化为有完备性证明的候选时刻集合。

## 取证与待核

- [1. Sungkawichai、Trakulthongchai，Eleven, twelve, and thirteen lonely runners，2026-11-28，猜想 1.2、定理 1.3](https://arxiv.org/abs/2604.23906v3)
- [2. Allikvere，Fourteen and fifteen lonely runners，2026-09-24，摘要](https://arxiv.org/abs/2609.02604v2)
- [3. Fei Peng，Relections and lonely runners，2026-12-13，摘要](https://arxiv.org/abs/2612.20846v1)
- [4. Priority note: new cases of the Lonely Runner Conjecture，2026-12-15，索引摘要第 2 项](https://aixiv.online/abs/2612.04941)
- [5. Hu、Jing，Near optimal gap in the Lonely Runner Conjecture，v1，2026-10-16，摘要](https://arxiv.org/abs/2610.23790v1)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
