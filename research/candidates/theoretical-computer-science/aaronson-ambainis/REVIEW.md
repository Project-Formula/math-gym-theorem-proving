# Aaronson–Ambainis 有界低次函数影响猜想 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

采用符号立方体和谱影响，相当于翻转差平方期望的四分之一，统一常数可吸收。与无承诺量子查询模拟相关，不是关于图灵机运行时间的 P 对 NP 分离。

## 进展与差距 · 2026-12-16

Turturean 定理 1.1 声称 c V^(5/2)/d⁶，因 0 ≤ V ≤ 1 蕴涵本题 k=6。12 月 Sra 又公布短证。未重放形式化，若无误已无此量词下的缺口。

## 语义与边界

V 为谱去掉常数项后的质量。常函数 V=0，n ≥ 1 仍能选坐标。独裁函数在 d=1 时迫使 c ≤ 1。允许实值，不能以布尔函数代替。

**完整否定**　每给定 c > 0 和整数 k ≥ 1，都能选合规函数、维度及次数上界使全部坐标严格低于阈值。

## 八小时内可独立检查的成果

可复核翻位影响与谱版本的精确因子、多项式坐标转换、或常数从强定量式到题面的转移。暂停作为开放题投放。

## 取证与待核

- [1. Aaronson、Ambainis，The Need for Structure in Quantum Speedups，2014-02，影响猜想](https://arxiv.org/abs/0911.0996v3)
- [2. David Turturean，A proof of the Aaronson-Ambainis conjecture，2026-11-06，p.5 定理 1.1](https://arxiv.org/abs/2611.09773v1)
- [3. Suvrit Sra，Another Short Proof of the AA Conjecture à la Turturean，v1，2026-12-14](https://suvrit.github.io/papers/aa/)

已有解决或反驳声明，隔离待核，暂不推荐。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
