# Caccetta–Häggkvist 猜想的有向三角形情形 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

Caccetta 与 Häggkvist 1978 年《On minimal digraphs with given girth》pp.181–187 的短圈猜想取长度上限 3。仅有最小出度条件。一般有向图可用二圈满足短圈结论，所以这里限定定向图。

## 进展与差距 · 2026-12-16

Hladký 等定理 1.2 的充分阈值为 0.3465n。Xiang 12 月稿定理 1.1 报告 677n/2000，证书未在这里重放，仍高于 n/3。指定长度的大圈工作不填补此差。

## 语义与边界

不对称条件取 u=v 排除自环。三点有向圈取等。两点双向弧说明排除二圈的必要性。四点单向圈揭示向下取整错误。

**完整否定**　给出一个非空、无反向弧对的定向图，每点出度达到向上取整阈值，且没有任何有向三角形。

## 八小时内可独立检查的成果

可验收带明确常数的全规模充分条件、某类非平凡定向图上的精确阈值。额外入度条件须列明。有限枚举须给出完备性。

## 取证与待核

- [1. Chucheng Xiang，Improved Out-Degree Density Thresholds，2026-12，v1，定理 1.1](https://hexagonmath.org/pdf/2612.00396v1)
- [2. Hladký、Král’、Norin，Counting flags in triangle-free digraphs，v4，2016，导言及主定理](https://arxiv.org/abs/0908.2791v4)
- [3. Grzesik、Jaworska、Kuc，Minimum outdegree forcing directed cycles，v1，2026，导言与引理 4.1](https://arxiv.org/abs/2611.22909v1)
- [4. Chucheng Xiang，Hexagon 2612.00396v1，2026-12-04，来源及证书说明，CC BY 4.0](https://hexagonmath.org/2612.00396v1)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
