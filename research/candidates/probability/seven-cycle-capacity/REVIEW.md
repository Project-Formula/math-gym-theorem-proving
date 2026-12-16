# 七圈零差错容量能否达到 θ 界 · 复核笔记

[题面](PROBLEM.md) · [声明](Statement.lean) · [元数据](candidate.json)

## 范围与关系

从 Shannon 容量问题选取七圈的 Lovász θ 上界是否紧这一判定命题。强积独立数的 k 次方根的上确界至多 θ，题面只问反向逼近，不要求某次有限幂取到。

## 进展与差距 · 2026-12-16

Itty 等定理 1 给出十次幂的 134753 码字。优化常数表 9a 在 700 次幂处列出 Kawane 的 >3.258840747759 报告，带星号、未经本地重放。θ 约 3.3177，仍需任意逼近或严格改进上界。

## 语义与边界

Fin 7 加法回绕，6 和 0 混淆。长度一可取 0、2、4，不能加第四个符号。空码过不了正阈值。否定需一个小于 θ 的统一指数上界。

**完整否定**　给出某个 0 < r < θ，并对每个正码长 k 的每本合法码证明大小至多 rᵏ。

## 八小时内可独立检查的成果

可验收显式码与可复核基数、乘积构造的速率界或任意码长的非平凡上界。单个码长的上界不能推出容量上界。

## 取证与待核

- [1. Lovász，On the Shannon Capacity of a Graph，IEEE Trans. IT 25，1979，p.5 推论 5](https://people.orie.cornell.edu/miketodd/cornellonly/or637/lovshannon.pdf)
- [2. Itty、Rosin、Carstensen、Reichman，Improved lower bounds for the Shannon capacity of odd cycles，2026-07，p.2 定理 1](https://arxiv.org/abs/2607.21517v2)
- [3. Optimization Constants，9a，KawaneC72026 条目及 700 次幂整数，2026-12-16 查阅](https://teorth.github.io/optimizationproblems/constants/9a.html)

初查未见覆盖上述完整命题的公认解决。仍需两位独立审阅者核对文献、完整否定与声明，排查依赖中可直接调用的答案。
