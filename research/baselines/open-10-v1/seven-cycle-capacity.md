# 07　七圈零差错容量能否达到 θ 界

[基线总表](README.md) · [英文题面](../../candidates/probability/seven-cycle-capacity/PROBLEM.md) · [Lean 声明](../../candidates/probability/seven-cycle-capacity/Statement.lean) · [初查笔记](../../candidates/probability/seven-cycle-capacity/REVIEW.md) · [类型检查记录](../../candidates/probability/seven-cycle-capacity/candidate.json)

**2026-12-16 · 维护者复核稿**　Tightness of the theta bound for the seven-cycle

目标为 `OpenCandidates.SevenCycle.statement`。需证对每个 0 < r < θ 都能找到速率严格大于 r 的码，θ ≈ 3.317667207394。

## 题面与 Lean 对照

`Fin 7` 加法模 7，0 和 6 相邻。`separated` 要求至少一坐标的符号既不相等也不相邻。对象是七圈本身的强积，不能换成补图。对长度 k ≥ 1、大小 M 的合法码，比较 M 的 k 次方根。目标是上确界达到 θ，无须某个有限 k 达到等号。

**完整反驳**须选一个固定的 0 < r < θ，证明所有长度 k、所有合法码都满足 M ≤ rᵏ。一个码长的精确最大值无法单独提供上述统一上界。

## 已知结果与参照

- **小码**　长度 1 可取 {0,2,4}，长度 2 存在 10 个码字，得到 √10。重复同一个码的乘积会保留原速率，不会自动提高它。
- **文献构造**　[Itty 等 v2，定理 1](https://arxiv.org/pdf/2607.21517v2#page=2)在长度 10 构造 134753 个码字，下界超过 3.258020。[动态常数表 9a](https://teorth.github.io/optimizationproblems/constants/9a.html)还列有长度 500、约 3.25883262 的 Tan 条目。这里没有重放这些大型构造。
- **待复核记录**　同表 KawaneC72026 以星号标识，长度 700，声称超过 3.258840747759329015143042308943。表中证书的 SHA-256 为 `349bffd2333796f9007f35db1e591b0215d6e43655e718f8d4f990b20908b9c7`。本次只用表中 360 位基数做整数幂比较，未验证码字两两分离。
- **上界**　[Lovász，1979，推论 5](https://people.orie.cornell.edu/miketodd/cornellonly/or637/lovshannon.pdf#page=5)给出 θ = 7 cos(π/7)/(1+cos(π/7))。只证明该上界仍缺从下方任意逼近。

## 如何比较答卷

先核查去重、分离和基数，再把 (k,M) 与 (j,N) 按 Mʲ 和 Nᵏ 精确比较。单码长纪录、容量下界和统一上界分别记录。若超过某篇旧文却低于已知构造，只能称超过该文。遇到星标记录先列两条证据再判断原创性。

**边界检查**　离线检查长度 2 的 10 个不同码字及全部 45 对，并核对两个文献数值的整数比较。数学构造与其基数的算术后果分别验收。

**下次复核**　复核 Kawane 的独立集证书和上游依赖。当前只核对公开基数所导出的速率，冻结前再查看记录表的星标。
