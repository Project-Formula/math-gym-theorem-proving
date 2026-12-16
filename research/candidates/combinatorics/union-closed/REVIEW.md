# Frankl 并封闭集族猜想 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

有限并封闭族的原频率问题。允许空集作为成员。底集中的多余元素不影响是否有见证。

## 进展与差距 · 2026-12-16

Gilmer 给出常数下界。Scandone 的全称证明 v2 已因命题 1.2 错误撤回。12 月 Shao、Zhou 报告 2807169/6944990 > 0.4042，Wang 报告成员数 ≤ 78。aiXiv 的 Morris 渐近 FC(k,n) 条目是另一命题。仍缺无限制的 1/2。鉴于历史解决声明，在待核区保留，先排查其他宣称。

## 语义与边界

非空并排除空族与仅含空集。正维完整幂集上每个元素恰好一半。三成员链 ∅、{0}、{0,1} 中 0 出现两次，不能向下取整。

**完整否定**　构造含非空成员的有限并封闭族，每个元素出现次数的两倍都严格小于族大小。

## 八小时内可独立检查的成果

可验收全规模的频率界、反例必须满足的结构约束或无限制底集上的成员数定理。高频元素必须在同一族中选取。

## 取证与待核

- [1. Gilmer，A constant lower bound for the union-closed sets conjecture，2022-11，摘要](https://arxiv.org/abs/2211.09055v2)
- [2. Scandone，A proof of the union-closed sets conjecture，2023-02-08，撤稿说明](https://arxiv.org/abs/2302.03484v2)
- [3. Shao、Zhou，A frequency bound above 0.4042 for union-closed families，2026-12-13，摘要](https://aixiv.online/abs/2612.04396)
- [4. Kaibo Wang，A Lean proof of the union-closed sets conjecture for families with at most 78 members，2026-12-14，摘要](https://aixiv.online/abs/2612.04921)
- [5. Morris’s asymptotic conjecture，2026-09，题名和范围](https://aixiv.online/abs/2609.02352)

已知全称稿已撤回，索引标签不可靠。暂不推荐，未将撤稿视为现行证明。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
