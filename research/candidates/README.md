# Lean 开放猜想候选池

截至 **2026-12-16**，共 25 份草案，含原有四题。**21 题通过文献初筛，4 题隔离待核**。均未冻结、未试跑、未获两位独立审阅者确认。候选不自动派发，正式题集仍由 [Open 10 清单](../../suites/open-10-v1.json) 管理。

| 状态 | 理论计算机科学 | 组合数学 | 概率与信息论 | 优化 | 总计 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 初查候选 | 11 | 4 | 3 | 3 | 21 |
| 隔离待核 | 1 | 1 | 1 | 1 | 4 |

## 本轮选定的十题

[打开十题复核结论与数学进展基线](../baselines/open-10-v1/README.md)。本轮选用下面初选表中的第 1、2、4、5、6、7、9、10 题，另加四面体 Turán 密度和 Fourier 熵与影响。各题的适用范围、已知界和待核声明保存在维护者目录，尚未正式冻结。

## 初选建议（保留原始顺序）

按复核价值排序。前两题分别校准非一致电路与统一算法。其余题让八小时内的局部工作能覆盖模型限制、定量界、精确结构、构造与反例。下面的理由供维护者讨论，不写入解题者题面。

| 顺序 | 题目与复核笔记 | 优先理由与主要审查点 |
| ---: | --- | --- |
| 1 | [半数团电路下界](theoretical-computer-science/half-clique-circuit-lower-bound/REVIEW.md) | P vs NP 的非一致加强版。能区分否定门受限结果与一般下界，先核对奇数取整、规模量词和共享。 |
| 2 | [统一 3-SAT](theoretical-computer-science/uniform-three-sat/REVIEW.md) | 直接对应 P ≠ NP。把近期次指数算法与多项式时间判定分开。检查编码代价、停机和计算模型转换是否实质推进目标。 |
| 3 | [Frege 证明规模](theoretical-computer-science/frege-proof-size/REVIEW.md) | 句法系统小，符号数下界和演算模拟有清楚的验收条件。需审查行复用和无限深度。 |
| 4 | [单调图性质的查询复杂度](theoretical-computer-science/graph-evasiveness/REVIEW.md) | 真实输入路径可以直接核验。可区分适用任意规模的性质族与小规模穷举。 |
| 5 | [Tuza 三角形覆盖](optimization/tuza-triangle-cover/REVIEW.md) | 打包和覆盖都有短的组合见证，整数比率的进展容易比较。须保留边不交条件。 |
| 6 | [七圈零差错容量](probability/seven-cycle-capacity/REVIEW.md) | 显式码有可核对的基数，任意码长的上界与单一码长构造在逻辑上差别清晰。 |
| 7 | [有向三角形](combinatorics/caccetta-haggkvist-triangle/REVIEW.md) | 最小出度阈值可以定量比较。常数改善、图族限制和额外入度假设易于分开。 |
| 8 | [多数函数与 ACC⁰](theoretical-computer-science/majority-acc/REVIEW.md) | 便于检查固定模数、深度与规模是否按正确顺序量化。可对比素数幂与混合模的成果。 |
| 9 | [通信对数秩](theoretical-computer-science/log-rank/REVIEW.md) | 协议树深度和实秩可独立核对。应先复查 12 月立方根量级的新报告。 |
| 10 | [孤独跑者](optimization/lonely-runner/REVIEW.md) | 连续时间与整数约束并存。可以核验对整族速度的结果，也能发现把同时性错改为逐人存在的漏洞。 |

### P 与 NP 的逻辑关系

以下按题面所问命题为真来读，采用标准多项式模拟与归约。这里的模型对应关系尚未在 Lean 中证明。

| 对象 | 结论的含义 |
| --- | --- |
| 统一 3-SAT | 不存在固定多项式时间判定器等价于 P ≠ NP。 |
| 半数团 | 对任意指数在任意起点之后均有困难规模，等价于 NP ⊈ P/poly，因而足以推出 P ≠ NP。 |
| CNF 短证书 | 不存在统一的限时验证器和多项式证书界，等价于 NP ≠ coNP，因而足以推出 P ≠ NP。 |
| 集合覆盖 | 以选集数为参数排除 FPT 算法，等价于 FPT ≠ W[2]，因而足以推出 P ≠ NP。按宇宙大小计时是另一问题。 |
| MCSP | 存在题定基和计费下的确定性多对一归约，给出该精确版本的 NP 完全性。若归约不存在，则 P ≠ NP。 |
| Frege | NP ≠ coNP 会推出固定演算的下界。排除该演算的短证明仍容许其他系统。 |
| 可达性、ACC⁰、图查询、通信、DNF | 分别约束非一致空间、常深模门、决策树、双人协议或谱集中。没有把这些下界或结构命题当作 P 与 NP 的分离。 |

统一 3-SAT、CNF 证书、集合覆盖、MCSP 各自内置所需的单带机定义。完整转移表的类型有限，机器不能随输入更换。MCSP 额外限制逐位输出，CNF 证书另有长度界，集合覆盖要求参数因子全可计算。避免同时选择太多需要重建同一套机器引理的题目。

## 初查候选 · 21 题

### 理论计算机科学 · 11 题

| 英文题面 | 核对材料 |
| --- | --- |
| [CNF 不可满足性的短证书](theoretical-computer-science/cnf-refutation-certificates/PROBLEM.md) | [Lean](theoretical-computer-science/cnf-refutation-certificates/Statement.lean) · [复核](theoretical-computer-science/cnf-refutation-certificates/REVIEW.md) · [元数据](theoretical-computer-science/cnf-refutation-certificates/candidate.json) |
| [有向可达性的分支程序下界](theoretical-computer-science/directed-reachability-bp/PROBLEM.md) | [Lean](theoretical-computer-science/directed-reachability-bp/Statement.lean) · [复核](theoretical-computer-science/directed-reachability-bp/REVIEW.md) · [元数据](theoretical-computer-science/directed-reachability-bp/candidate.json) |
| [经典 Frege 系统的证明规模](theoretical-computer-science/frege-proof-size/PROBLEM.md) | [Lean](theoretical-computer-science/frege-proof-size/Statement.lean) · [复核](theoretical-computer-science/frege-proof-size/REVIEW.md) · [元数据](theoretical-computer-science/frege-proof-size/candidate.json) |
| [单调图性质的查询复杂度](theoretical-computer-science/graph-evasiveness/PROBLEM.md) | [Lean](theoretical-computer-science/graph-evasiveness/Statement.lean) · [复核](theoretical-computer-science/graph-evasiveness/REVIEW.md) · [元数据](theoretical-computer-science/graph-evasiveness/candidate.json) |
| [半数顶点 CLIQUE 的一般布尔电路下界](theoretical-computer-science/half-clique-circuit-lower-bound/PROBLEM.md) | [Lean](theoretical-computer-science/half-clique-circuit-lower-bound/Statement.lean) · [复核](theoretical-computer-science/half-clique-circuit-lower-bound/REVIEW.md) · [元数据](theoretical-computer-science/half-clique-circuit-lower-bound/candidate.json) |
| [确定性通信的对数秩猜想](theoretical-computer-science/log-rank/PROBLEM.md) | [Lean](theoretical-computer-science/log-rank/Statement.lean) · [复核](theoretical-computer-science/log-rank/REVIEW.md) · [元数据](theoretical-computer-science/log-rank/candidate.json) |
| [多数函数与 ACC⁰ 电路](theoretical-computer-science/majority-acc/PROBLEM.md) | [Lean](theoretical-computer-science/majority-acc/Statement.lean) · [复核](theoretical-computer-science/majority-acc/REVIEW.md) · [元数据](theoretical-computer-science/majority-acc/candidate.json) |
| [Mansour 的 DNF 频谱集中猜想](theoretical-computer-science/mansour-dnf/PROBLEM.md) | [Lean](theoretical-computer-science/mansour-dnf/Statement.lean) · [复核](theoretical-computer-science/mansour-dnf/REVIEW.md) · [元数据](theoretical-computer-science/mansour-dnf/candidate.json) |
| [从 3-SAT 到最小电路规模的多对一归约](theoretical-computer-science/mcsp-many-one/PROBLEM.md) | [Lean](theoretical-computer-science/mcsp-many-one/Statement.lean) · [复核](theoretical-computer-science/mcsp-many-one/REVIEW.md) · [元数据](theoretical-computer-science/mcsp-many-one/candidate.json) |
| [以选集数为参数的集合覆盖](theoretical-computer-science/parameterized-set-cover/PROBLEM.md) | [Lean](theoretical-computer-science/parameterized-set-cover/Statement.lean) · [复核](theoretical-computer-science/parameterized-set-cover/REVIEW.md) · [元数据](theoretical-computer-science/parameterized-set-cover/candidate.json) |
| [3-SAT 不存在统一多项式时间算法](theoretical-computer-science/uniform-three-sat/PROBLEM.md) | [Lean](theoretical-computer-science/uniform-three-sat/Statement.lean) · [复核](theoretical-computer-science/uniform-three-sat/REVIEW.md) · [元数据](theoretical-computer-science/uniform-three-sat/candidate.json) |

### 组合数学 · 4 题

| 英文题面 | 核对材料 |
| --- | --- |
| [Caccetta–Häggkvist 猜想的有向三角形情形](combinatorics/caccetta-haggkvist-triangle/PROBLEM.md) | [Lean](combinatorics/caccetta-haggkvist-triangle/Statement.lean) · [复核](combinatorics/caccetta-haggkvist-triangle/REVIEW.md) · [元数据](combinatorics/caccetta-haggkvist-triangle/candidate.json) |
| [Hadamard 矩阵的存在阶数](combinatorics/hadamard-orders/PROBLEM.md) | [Lean](combinatorics/hadamard-orders/Statement.lean) · [复核](combinatorics/hadamard-orders/REVIEW.md) · [元数据](combinatorics/hadamard-orders/candidate.json) |
| [43 点上的单色五团](combinatorics/ramsey-five-five/PROBLEM.md) | [Lean](combinatorics/ramsey-five-five/Statement.lean) · [复核](combinatorics/ramsey-five-five/REVIEW.md) · [元数据](combinatorics/ramsey-five-five/candidate.json) |
| [四面体的 Turán 密度](combinatorics/tetrahedron-density/PROBLEM.md) | [Lean](combinatorics/tetrahedron-density/Statement.lean) · [复核](combinatorics/tetrahedron-density/REVIEW.md) · [元数据](combinatorics/tetrahedron-density/candidate.json) |

### 概率与信息论 · 3 题

| 英文题面 | 核对材料 |
| --- | --- |
| [Fourier 熵与总影响猜想](probability/fourier-entropy-influence/PROBLEM.md) | [Lean](probability/fourier-entropy-influence/Statement.lean) · [复核](probability/fourier-entropy-influence/REVIEW.md) · [元数据](probability/fourier-entropy-influence/candidate.json) |
| [线性阈值函数的 BKS 低阶 Fourier 权重猜想](probability/ltf-fourier-bks/PROBLEM.md) | [Lean](probability/ltf-fourier-bks/Statement.lean) · [复核](probability/ltf-fourier-bks/REVIEW.md) · [元数据](probability/ltf-fourier-bks/candidate.json) |
| [七圈零差错容量能否达到 θ 界](probability/seven-cycle-capacity/PROBLEM.md) | [Lean](probability/seven-cycle-capacity/Statement.lean) · [复核](probability/seven-cycle-capacity/REVIEW.md) · [元数据](probability/seven-cycle-capacity/candidate.json) |

### 优化 · 3 题

| 英文题面 | 核对材料 |
| --- | --- |
| [孤独跑者的同步距离下界](optimization/lonely-runner/PROBLEM.md) | [Lean](optimization/lonely-runner/Statement.lean) · [复核](optimization/lonely-runner/REVIEW.md) · [元数据](optimization/lonely-runner/candidate.json) |
| [对称度量旅行商问题的 4/3 猜想](optimization/metric-tsp-four-thirds/PROBLEM.md) | [Lean](optimization/metric-tsp-four-thirds/Statement.lean) · [复核](optimization/metric-tsp-four-thirds/REVIEW.md) · [元数据](optimization/metric-tsp-four-thirds/candidate.json) |
| [Tuza 三角形边打包与覆盖猜想](optimization/tuza-triangle-cover/PROBLEM.md) | [Lean](optimization/tuza-triangle-cover/Statement.lean) · [复核](optimization/tuza-triangle-cover/REVIEW.md) · [元数据](optimization/tuza-triangle-cover/candidate.json) |

## 解决声明或争议待核 · 4 题

| 英文题面 | 待核原因 | 核对材料 |
| --- | --- | --- |
| [Aaronson–Ambainis 有界低次函数影响猜想](theoretical-computer-science/aaronson-ambainis/PROBLEM.md) | 定量证明及后续简证 | [Lean](theoretical-computer-science/aaronson-ambainis/Statement.lean) · [复核](theoretical-computer-science/aaronson-ambainis/REVIEW.md) · [元数据](theoretical-computer-science/aaronson-ambainis/candidate.json) |
| [Frankl 并封闭集族猜想](combinatorics/union-closed/PROBLEM.md) | 历史全称稿撤回，另有索引误标 | [Lean](combinatorics/union-closed/Statement.lean) · [复核](combinatorics/union-closed/REVIEW.md) · [元数据](combinatorics/union-closed/candidate.json) |
| [有限偏序的三分之一至三分之二猜想](probability/balanced-pair/PROBLEM.md) | 12 月计算机辅助证明 v2，需复核证书转换 | [Lean](probability/balanced-pair/Statement.lean) · [复核](probability/balanced-pair/REVIEW.md) · [元数据](probability/balanced-pair/candidate.json) |
| [Komlós 向量符号平衡](optimization/komlos-signing/PROBLEM.md) | 两份全称证明报告 | [Lean](optimization/komlos-signing/Statement.lean) · [复核](optimization/komlos-signing/REVIEW.md) · [元数据](optimization/komlos-signing/candidate.json) |

## 重合、证据和使用边界

- 已逐一对照 [Solved 15](../../tasks/manifest.json) 的 ID 和主题。BKS 与[既有 LTF 题](../../tasks/public/probability/ltf-low-degree-fourier-weight/PROBLEM.md) 的对象、分布、常数项及符号约定相同，下界从 0.55100929 提至 2/π。保留原候选，优先十题不选。旧 PAC 样本复杂度题与 DNF 频谱集中目标不同。未发现其余同命题或仅换参数的条目。
- 池内的 FEI、Mansour、BKS 都涉及布尔谱，但分别控制熵、稀疏近似与阈值函数低阶质量。FEI 与 Mansour 的已知联系使二者不宜同轮。Tuza 考查无向图的边打包与覆盖，有向三角形考查定向图的出度条件。CNF 证书允许任意限时验证器，Frege 固定推理规则。半数团排除小电路，MCSP 研究归约到电路最小化判定的可能性。
- 以原论文、具体版本和声明日期为依据。笔记区分期刊结果、预印本报告、带证书的计算和二手索引。没有重放外部证明或证书。动态状态页按查阅日期记载，不保证收尽所有新稿。对历史撤稿、错误索引和新解声明分别记录，未发现解决不能用作开放性证明。
- 互评依[四维协议](../../protocols/open-review-v1/system.zh.txt)。数学洞察须指向主要障碍，数学进展列出最强已证结论及其额外条件，形式化正确性按独立检查和依赖判定，证明表达须能追踪到声明与未证义务。复现已知界与改善已知界分开记录。卡内举例不是评分子问。
- 阈值变化、主动改题或新发现的解决声明都要重审。当前四份待核记录中，Frankl 涉及已撤回的全称稿与误标，另三份有直接覆盖命题的证明声明。均不计入 21 道初查候选。

## 本地核对 · 2026-12-16

25 份 `Statement.lean` 在断网只读容器中合并检查通过。按 ID 排序，保留一个 `import Mathlib`，串接每份独立命名空间，逐项追加 `#check (P : Prop)`、`#check (¬ P : Prop)` 和 `#print axioms P`，P 取元数据中的完整目标名。用同一进程执行 `lean -j 3 --stdin`，退出码 0。每卡保存文件 SHA-256 和实际依赖列表。

| 核对项 | 记录 |
| --- | --- |
| 版本 | Lean 4.33.1，x86_64 Linux，提交 `819816b2e0a3bf405af45ae5c7af2491d8f5bee6` |
| 环境比对 | [协议](../../protocols/open-8h-v2/protocol.json) 的 Lean 二进制 SHA-256 `e8baaa71855a616dc351028f3ad2200051b0671f423a1696a100e809302d5550` 与本地一致。Mathlib 检出提交为 `0df444a360eaa60ab8c11dca51a86af692955474`。未单独重建完整依赖锁。 |
| 类型与依赖 | 25 个闭合命题、25 个整体否定均为 Prop。定义依赖仅出现 `propext`、`Classical.choice`、`Quot.sound`。无新增公理、占位证明或跨候选导入。 |
| 文件 | 25 个互异 ID、英文标题和命名空间，各四件套。检查标题对应、来源字段、英文题面、禁用公式标记、引用路径、完整否定说明及旧题 ID。 |
| 独立小例 | 用 Python 对照有限定义。枚举 1–5 点全部定向图及简单图核对有向三角形和 Tuza 界，枚举三元底集上的全部子集族核对并封闭条件和频率边界，枚举 0–3 维全部布尔函数核对 Parseval 和翻位影响。两变量、每子句至多三个文字、至多两个子句的 7,311 个 CNF 输入均通过编码往返检查。 |
| 负对照 | 四点单向环暴露错误的向下取整，六点两个三角形暴露遗漏割约束，常函数暴露遗漏常数项，三点仅一对可比的偏序暴露误用严格区间。小例为独立实现，不是 Lean 证明或正式验收器的负对照。 |

`typecheck = passed` 只记录合并声明的类型检查。两位独立复核、完整语义验收、正式环境隔离检查、难度校准和模型试跑均未完成。未改正式题包或清单。

## 每题如何保存

沿用 `research/candidates/<domain>/<slug>/`。一个 ID 对应一个命题，按数学领域命名。同一个候选只有一份工作副本。已冻结的题目如果改变结论、假设或量词，另建版本。

| 文件 | 用途 |
| --- | --- |
| `PROBLEM.md` | 英文题面。只写对象、条件和一个主问题，省去证明路线与分步提示 |
| `Statement.lean` | 自包含的数学定义和闭合命题 `def statement : Prop := …`。正向目标为该命题，反向目标为其整体否定。这里没有假证明或新增公理 |
| `candidate.json` | ID、文献版本、初查日期、状态、目标名、环境、复核和试跑记录。按 `*/*/candidate.json` 读出候选，无需维护第二份可执行清单 |
| `REVIEW.md` | 已知结果、与母问题的关系、语义检查、可疑边界和待复核事项。供选题讨论，不能随题面发给模型 |

`open_unconfirmed` 仅表示初查后列为可能仍开放的问题。`claim_pending` 指新解声明或历史争议待核。`typecheck`、`semantic_review` 和 `pilot` 分开记录。候选不设置百分制分数。实验采用统一的[四维互评规则](../../protocols/open-review-v1/system.zh.txt)，不为单题指定给分路线。

## 题面写法

英文标题与 `candidate.json` 的 `title` 保持一致，中文索引可用 `title_zh`。先定义对象、参数与边界，再用 **Question** 提出一个可证或可反驳的命题。短公式用 Unicode 数学符号，关键不等式单独成行。长公式可以先命名其中的量，保留求和范围和量词顺序。题面应在纯文本、桌面 Markdown 预览和 GitHub 上都能读懂，避免依赖 LaTeX 插件、图片或外部渲染服务。维护者笔记和索引可用中文。

## 入选与冻结

正式入选须按[开放题规则](../../design/open-peer/README.md)和[评测说明](../../harness/campaign/README.md)复核来源、许可、数学合同、正反方向、公开依赖泄题风险及两份独立意见。候选不要求已有完整证明，旧已解题的参考证明要求不变。

核准后沿用 `tasks/public/<domain>/<slug>/` 和 `tasks/private/<domain>/<slug>/` 的同一 ID。清单保留 id、title、public、private、task_sha256，并增加 status_at_freeze=open、checked_at、source、reviewers（两位不同复核者）及 review_sha256。核定十题后才能冻结。历史题包、成绩与候选档案分开保留。Git 中的 private 目录仅隔离求解容器，未公开材料应放受限存储。
