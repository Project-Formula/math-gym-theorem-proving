# 10　孤独跑者的同步距离下界

[基线总表](README.md) · [英文题面](../../candidates/optimization/lonely-runner/PROBLEM.md) · [Lean 声明](../../candidates/optimization/lonely-runner/Statement.lean) · [初查笔记](../../candidates/optimization/lonely-runner/REVIEW.md) · [类型检查记录](../../candidates/optimization/lonely-runner/candidate.json)

**2026-12-16 · 维护者复核稿**　Simultaneous separation in the lonely runner conjecture

目标为 `OpenCandidates.LonelyRunner.statement`。需对每个 k 和每组合法速度找到同一个时刻，使全部距离至少 1/(k+1)。

## 题面与 Lean 对照

`v` 可取负值、重复，禁止零。距离为到最近整数的距离，因此对所有整数 z 的不等式与题面等价。t 在速度下标和整数之前选取。先取绝对值再去重，设剩下 s 个互异正速度，则 1/(s+1) ≥ 1/(k+1)，同一个 t 可复用。反向直接取正且互异的实例。

**完整反驳**需要一组非零整数速度，使任意实数 t 下总有某个 i、z 满足 (k+1)|tvᵢ−z| < 1。有限时间网格上没有找到好时刻，仍须证明网格完备。

## 已知结果与参照

- **普适弱界**　时间以 1 为周期，每个非零整数速度在 [0,1) 上距离小于 δ 的时间测度为 2δ，其中 0 < δ ≤ 1/2。并集界对 δ < 1/(2k) 给出共同好时刻，再由紧致性达到 1/(2k)。[Hu 与 Jing v1，定理 1.1](https://arxiv.org/pdf/2610.23790v1#page=3)对 s ≥ 2 个互异正速度报告严格大于 (1+c)/(2s) 的保证，c 是某个绝对正常数。
- **有限人数**　[Sungkawichai 与 Trakulthongchai v3，定理 1.3](https://arxiv.org/pdf/2604.23906v3#page=2)报告 k ≤ 12。[Allikvere v2，定理 1.1](https://arxiv.org/pdf/2609.02604v2#page=1)报告总人数 14 和 15，对应本题 k=13、14。未在本地重跑其计算证明。
- **无限受限族**　[Peng v1，定理 1.1](https://arxiv.org/pdf/2612.20846v1#page=1)报告存在固定 ε > 0，当 s 充分大、互异正速度均不超过 (2+ε)s 时得到精确门槛。结论依赖速度上限。

## 如何比较答卷

列出同时覆盖的 k、速度限制、是否达到精确常数和时间构造的完备性。统一弱界与有界人数的精确结论各有所长。若对速度集合归一化，须给出把新时间还原至原速度的公式。

**边界检查**　k=1 可取 t=1/(2|v₁|)。速度 1 至 k 在 t=1/(k+1) 达到所需最小距离，圆上 0,t,…,kt 的最小间隙至多 1/(k+1)，所以界是尖锐的。离线检查从 1 至 8 选出的所有非空速度集。逐个检查紧区间 [0,1] 内约束取等的有理时刻，非空闭可行集的左端点必在其中。另核负号与重复速度。

**下次复核**　复核计算机辅助结果所需的枚举证书、人数口径及速度范围，另查最新有限规模声明。
