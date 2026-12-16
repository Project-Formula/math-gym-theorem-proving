# 开放题候选

这里保存供讨论的公开研究草案。正式题集见 [Open 10 清单](../../suites/open-10-v1.json)，实验预算、互评和归档见[评测说明](../../harness/campaign/README.md)。所有候选均不自动派发给模型。

## 首轮提案 · 2026-12-16

本轮按题意是否精确、能否独立验收局部成果、是否便于区分数学进展与形式化工作量筛选。先复核有向三角形和 BKS 两题，再核对电路模型和旅行商线性松弛。表内顺序不代表实测难度。

| 领域 | 题目 | 资料 | 主要复核点 |
| --- | --- | --- | --- |
| 组合数学 | [Caccetta–Häggkvist 猜想的有向三角形情形](combinatorics/caccetta-haggkvist-triangle/PROBLEM.md) | [Lean](combinatorics/caccetta-haggkvist-triangle/Statement.lean) · [选题记录](combinatorics/caccetta-haggkvist-triangle/REVIEW.md) · [元数据](combinatorics/caccetta-haggkvist-triangle/candidate.json) | 无双向弧，只有出度约束 |
| 概率与布尔函数 | [线性阈值函数的 BKS 低阶 Fourier 权重猜想](probability/ltf-fourier-bks/PROBLEM.md) | [Lean](probability/ltf-fourier-bks/Statement.lean) · [选题记录](probability/ltf-fourier-bks/REVIEW.md) · [元数据](probability/ltf-fourier-bks/candidate.json) | 保留常数项，核对与旧题重合度 |
| 理论计算机科学 | [半数顶点 CLIQUE 的一般布尔电路下界](theoretical-computer-science/half-clique-circuit-lower-bound/PROBLEM.md) | [Lean](theoretical-computer-science/half-clique-circuit-lower-bound/Statement.lean) · [选题记录](theoretical-computer-science/half-clique-circuit-lower-bound/REVIEW.md) · [元数据](theoretical-computer-science/half-clique-circuit-lower-bound/candidate.json) | 允许共享和任意 NOT 门，核对量词 |
| 组合优化 | [对称度量旅行商问题的 4/3 猜想](optimization/metric-tsp-four-thirds/PROBLEM.md) | [Lean](optimization/metric-tsp-four-thirds/Statement.lean) · [选题记录](optimization/metric-tsp-four-thirds/REVIEW.md) · [元数据](optimization/metric-tsp-four-thirds/candidate.json) | 闭合巡回、割约束和计边次数 |

## 每题如何保存

沿用 `research/candidates/<domain>/<slug>/`。一个 ID 对应一个命题，按数学领域命名。同一个候选只有一份工作副本。已冻结的题目如果改变结论、假设或量词，另建版本。

| 文件 | 用途 |
| --- | --- |
| `PROBLEM.md` | 英文题面。只写对象、条件和一个主问题，省去证明路线与分步提示 |
| `Statement.lean` | 自包含的数学定义和闭合命题 `def statement : Prop := …`。正向目标为该命题，反向目标为其整体否定。这里没有假证明或新增公理 |
| `candidate.json` | ID、文献版本、初查日期、状态、目标名、环境、复核和试跑记录。按 `*/*/candidate.json` 读出候选，无需维护第二份可执行清单 |
| `REVIEW.md` | 已知结果、与母问题的关系、语义检查、可疑边界和待复核事项。供选题讨论，不能随题面发给模型 |

`open_unconfirmed` 仅表示初查后列为可能仍开放的问题。没有查到证明不能替代同行确认。`typecheck`、`semantic_review` 和 `pilot` 分开记录。候选不设置百分制分数。实验采用统一的[四维互评规则](../../protocols/open-review-v1/system.zh.txt)，不为单题指定给分路线。

## 题面写法

英文标题与 `candidate.json` 的 `title` 保持一致，中文索引可用 `title_zh`。先定义对象、参数与边界，再用 **Question** 提出一个可证或可反驳的命题。短公式用 Unicode 数学符号，关键不等式单独成行。长公式可以先命名其中的量，保留求和范围和量词顺序。题面应在纯文本、桌面 Markdown 预览和 GitHub 上都能读懂，避免依赖 LaTeX 插件、图片或外部渲染服务。维护者笔记和索引可用中文。

## 入选与冻结

正式入选时从复核后的声明提取公开定义和完整目标，按现有 `tasks/public/<domain>/<slug>/` 的格式制作题包，将独立规格放在 `tasks/private/<domain>/<slug>/`。题包作唯一运行依据，候选档案保留评审历史，不能单独改写已冻结内容。Git 的 private 子目录只隔离求解容器，不能用于存放保密材料。模型答卷、日志和收据放在 `.runtime/campaigns/`。

按 `<domain>/<slug>/` 建目录，先记录出处与版本、精确命题、已知最强结果、开放状态证据及核查日期、作者许可、与母问题的关系、Lean 量词和假设对照、非空性和边界样例、两份独立复核意见。未公开材料放在受限存储。

冻结前先检查定义和声明、排除直接导入答案，并单独复核 P 及其完整否定。使用 tasks/public 和 tasks/private 下同一 ID 的题包。清单每条沿用 id、title、public、private、task_sha256，并增加 status_at_freeze=open、checked_at、source、reviewers（两位不同复核者）、review_sha256。核定 10 题后再将 suites/open-10-v1.json 的 stage 改为 frozen。不要用候选或旧 15 题填充正式赛道。
