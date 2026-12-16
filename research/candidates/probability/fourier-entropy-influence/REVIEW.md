# Fourier 熵与总影响猜想 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

Friedgut–Kalai 的全体布尔函数版本。谱总影响等于翻位影响和。自然对数只改统一常数。BKS 只看仿射阈值低阶质量，旧题的下界不能替代全谱熵不等式。

## 进展与差距 · 2026-12-16

González 等定理 1.3 涵盖若干分离条件。Shmalo 10 月稿处理 LTF，11 月稿只给对称函数层内熵的尖锐常数。aiXiv 将 2609.01711 标作解决，但对应原稿 2609.15388 研究平面渗流穿越事件，未声称对任意布尔函数成立。仍需不依赖维度或结构的统一 C。

## 语义与边界

Real.log 0 = 0 符合零项约定。常函数 H=I=0。独裁函数 H=0、I=1。完整否定必须让任何候选常数失败。

**完整否定**　每给定 C > 0，都能选某维和某布尔函数使 H > C I。固定正影响的单个例子不够。

## 八小时内可独立检查的成果

可验收无限函数族上的统一常数，或有显式损失的结构归约。只证 Parseval 等式尚未控制熵。

## 取证与待核

- [1. González、MacManus、Pereyra，Further evidence towards the Fourier Entropy-Influence conjecture，2026-06，p.2 FEI Conjecture 及定理 1.3](https://arxiv.org/abs/2606.00246v2)
- [2. Shmalo，Fourier entropy of threshold functions and their compositions，2026-10，摘要](https://arxiv.org/abs/2610.16069v1)
- [3. Shmalo，Entropy and singularity of spectral and pivotal sets in planar percolation，2026-09，摘要](https://arxiv.org/abs/2609.15388v1)
- [4. Shmalo，A sharp within-level Fourier entropy bound for symmetric Boolean functions，2026-11-22，摘要](https://aixiv.online/abs/2611.02396)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
