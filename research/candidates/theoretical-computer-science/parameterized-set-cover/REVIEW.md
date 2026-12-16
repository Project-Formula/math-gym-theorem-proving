# 以选集数为参数的集合覆盖 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

Set Cover 以选集数为参数是 W[2] 完全的。题目等价于 FPT ≠ W[2]，足以推出 P ≠ NP，逆向未知。k 大于列数可截断，统一图灵机的多项式模拟仅改变可计算因子和固定指数。

## 进展与差距 · 2026-12-16

Guruswami、Ren §1 给出精确问题的分类及近似版本的 W[1] 困难性。其 ETH 条件不可视为已证。Koana、Kumabe 12 月研究的是按宇宙大小计的次指数时间，与这里的 k 不同。穷举至多 k 列给出可变指数，缺口为指数能否与 k 无关。

## 语义与边界

Computable 要求 f 全可计算。行主序编码含三个分隔符，空宇宙可零列覆盖，正行数和零列数时不可行。相同列的编号不同。

**完整否定**　给出一台固定机器、一个全可计算因子和一个固定指数，在所述时限内对所有实例正确。

## 八小时内可独立检查的成果

可验收参数有界增长且保持可行性的归约、显式计时的受限 FPT 算法，或一类分支策略的下界。固定 k 的穷举不足以否定。

## 取证与待核

- [1. Guruswami、Ren，Almost Optimal FPT Inapproximability for k-SetCover，2026-09，§1 p.2](https://arxiv.org/abs/2609.19685v1)
- [2. Koana、Kumabe，On Problems Exactly as Hard as FPT = W［1］，2026-12-07，摘要](https://arxiv.org/abs/2612.10657v1)
- [3. OpenAI，Working with academic communities to build scientific understanding，2026-10，The Exponential Time Hypothesis is false 节，研究声明](https://openai.com/index/building-scientific-understanding-with-academic-communities/)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
