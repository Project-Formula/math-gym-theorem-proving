# 开放题互评工作区

入口是仓库根目录下的 `python3 -B -m scripts.campaign`。Python 3.11+，沿用 [peer_review 的依赖](../peer_review/requirements.txt)。`demo` 是纯本地模拟。只有 `solve` 和 `review` 会调用模型，且必须显式提供 `--allow-paid`、正数请求上限、冻结的本机配置与预算。不要将密钥放进配置、提交物或 Git。

## 离线使用

```sh
python3 -B design/open-peer/preview.py
python3 -B -m scripts.campaign demo .runtime/campaigns/example
python3 -B -m scripts.campaign status .runtime/campaigns/example
python3 -B -m unittest discover -s tests/campaign
python3 -B -m unittest discover -s tests/peer_review
```

重复执行同一 demo 不会重评。可用多个 `--task <domain>/<slug>` 选择原 15 题中的若干题来测试规模。模拟器用脚本生成工具响应、验收数据和分数，其中一家故意不作答。它不使用任何模型或 Docker，不能用于排行榜。真实 Lean 检查另行执行。

## 目录和版本

- `tasks/{public,private}/<domain>/<slug>` 只放正式题包和独立验收规格。旧题包、旧 2 小时协议和历史评审保留原处。已构建镜像绑定控制器指纹，修改控制器后如需重建运行环境应使用新 release，历史结果无需重跑。
- [题集](../../suites/)和[候选卡说明](../../research/candidates/README.md)区分已解和开放。Open 10 清单当前为空且标为草案，禁止正式启动。题目核定后在开放题清单写入完整条目。新题要求使用单一 Task 命名空间和一条闭合的主命题，包含全部量词。反驳时保持声明名，将整个命题取否定。验收检查完整类型，不能仅在原结论前添加否定。
- 新实验使用[中文求解提示词 v3](../../protocols/open-8h-v3/system-prompt.txt)，要求尽早保存可独立审计的部分成果。末尾逐字包含[裁判提示词](../../protocols/open-review-v1/system.zh.txt)中的完整评分细则。准备环境和创建实验时会检查两者一致性。旧版提示词和已冻结的实验保留原样，新实验请用 v3 重新准备环境。
- [求解预算](../../protocols/open-8h-v3/protocol.json)和[评审协议](../../protocols/open-review-v1/protocol.json)分开版本化。每题每模型有效时间上限 8 小时，512 次回答、2048 次工具、累计 2097152 个输出 token 和最后 600 秒的收尾提醒暂用试跑值。上下文和提交上限按字节计，需在五家预检后校准。
- `.runtime/cache/` 放共用依赖。每个 release 通过只读挂载固定的代码、协议及题包，公用环境不挂载私有目录。每个求解槽使用全新禁网工作容器。只有宿主机调用模型。镜像、工具链和 Mathlib 依赖必须已在本机存在。
- `.runtime/local/` 只存本机路由配置。不要将整个 `.runtime/` 发给模型、对外发布或提交 Git。

## 独立调度与有效计时

`solve` 和 `demo` 独立接受三个参数。下面的命令只运行离线模拟，用脚本请求模拟工具，既不加载 Docker，也不调用模型。

```sh
python3 -B -m scripts.campaign demo .runtime/campaigns/clock-demo-v3 --parallel 5 --relay-limit 2 --lean-parallel 1
python3 -B -m scripts.campaign status .runtime/campaigns/clock-demo-v3
```

| 参数 | 求解默认值 | 控制范围 |
| --- | --- | --- |
| `--parallel` | 5 | 同时工作的模型数，1–5。每家一次只做一道题 |
| `--relay-limit` | 2 | GPT 和 Gemini 的共享请求上限，1–2。选 1 时两者的本地排队单独记录 |
| `--lean-parallel` | 1 | 当前实验的本地公开工具执行位，1–5。初始化、检查、空闲驻留共用此上限，独立的最终批量验收不占求解时间 |

每个执行位最多使用 2 CPU、8 GiB。云端请求不占用执行位。三个公开工具按到达顺序取得执行位。读文件和查库不会单独触发 Mathlib 预热。首次检查代码前先加载 Mathlib，并用独立空文件预热固定定义与目标。空文件必须能编译且不能通过主目标验收，预热不占用研究时间或工具次数。只为同一题目、同一模型、同一次尝试保留空闲编译器。执行位换人或换题时先关闭原容器，再启动全新的禁网容器和独立 UUID 目录。只读共享固定工具链、依赖和公开题包。模型每次传递完整源码，重新载入环境无需恢复另一份答卷的编译器状态。频繁切换会增加实际经过时间。多个独立实验各自有上限，同一台机器同时运行多个实验时应合并考虑物理资源。

**预算规则**　`open-8h-v3` 对每个模型的每道题独立累计 28,800 秒。主机在取得请求通道或本地执行位并完成初始化后，使用单调时钟测量每次运行。容器只接收本次工具剩余额度。

- 计入成功的模型请求往返、读文件、查库、检查 Lean 的执行时间。供应商内部排队无法与模型推理拆开，计入往返。编译报错照计。单次 Lean 检查达到 600 秒或更短的剩余上限时，按该上限计时并丢弃超时进程。超出总额度返回的回复记录实际往返时间和用量，超出部分单列在 `overrun_seconds`。有效计时封顶，不接收迟到提交。
- 不计入中转和本地等候、启动或更换容器、保存和提交的管理开销、暂停、基础设施失败以及最终验收。故障不自动重发模型请求。成功回执连同耗时一起落盘，逐个工具保存进度，恢复时先处理剩余工具。先前已用的时间、token 和工具次数继续累计。
- `status`、`run.json`、`reports/report.json` 按答卷记录 `elapsed_seconds`、`active_seconds`、`remaining_seconds`、模型与工具用时、两类排队、初始化、故障和暂停。正在执行的操作在返回后结算。额外管理时间和未正常退出期间无法归类的时间归入 `other_elapsed_seconds`，不扣额度。进程被强制终止且没有回执的模型请求仍须核账。
- 既有 2 小时赛道、历史 v1/v2 目录保持原始口径。新计时方式需要新建 release 与实验，禁止把旧计时结果接到新协议续跑。

## 求解成果

`check_lean` 仍是开发检查。它比较正向目标，反驳和局部证明可能编译成功但不匹配主目标。`save_progress` 保存独立完整快照并继续。以下是工具参数的结构示意，示例只检验机制，不代表有数学价值。

```json
{
  "direction": "prove",
  "task": "",
  "progress": "import Foundation\ntheorem Example.localClaim : True := by trivial",
  "claims": [
    {"name":"Example.localClaim","assumptions":"无","relevance":"仅为演示","gap":"尚未处理主命题"}
  ],
  "notes": "演示单独保存一个引理"
}
```

可用方向为 `prove` 和 `refute`。两个文件单独编译，不能互相导入。最多列 12 个局部声明。最终调用 `submit_research` 提交同样格式的整包。`submit_proof` 兼容只提交正向主证明。正式提交优先，随后是最新主动快照，再后是最近一次有实质 Lean 内容的检查。仅在没有上述代码时，最终回复中唯一的 Lean 代码块可作为回退。不会从不同时间拼接或按得分挑选。多段不明确的最终代码需要核对。每个快照有哈希和单独的文件，后续查库不会覆盖主动选择。

局部声明单独审计传递依赖。检查一条局部定理通过不代表解决主目标。假设是否合理、引理是否切中难点仍需要评审。验收器对同一批任务共享 Mathlib 导入，每个答卷文件使用独立环境，候选代码不能使用验收规格作为前提。

## 正式流程与安全边界

1. `prepare <release-dir>` 需要 `--suite`、`--dependencies`、`--toolchain`、`--image`。使用本地已有的兼容公开镜像。已解题校准必须明确给 `--task`。开放题必须是十题冻结清单。准备阶段不请求模型。
2. 配置参考 [profiles.example.json](../providers/profiles.example.json)。仅复制到本机。GPT、Gemini 共用中转并发池，其他三家走官方渠道。填写确切版本和已核实的 HTTPS 根地址。这里复用 Chat Completions 或现有自定义适配器契约，非兼容服务需提供转换器和源码指纹。必须检查真正的供应商归属、工具回放、实际模型回执、上下文和用量，不应从路由标签推断这些已经验证。
3. `init <campaign-dir>` 需要 `--release`、`--profiles`、`--budget-micros`。单次上限 `max_request_micros` 和总预算用相同货币的百万分之一为单位，按每次请求的保守上界预留。它只约束本地预留值，不能代替供应商账单或识别配错的价格。模型配置只存摘要与型号，不把 URL、密钥或路由配置交给裁判。
4. 求解和互评都需另行获得付费授权。两阶段之间用 `verify <campaign-dir> --release <release-dir>` 做独立本地验收。只有所有作答槽封存之后才生成匿名材料。单次调用的 `--max-requests` 对所有通道合计生效，求解默认模型并发 5、中转并发 2，评审保持模型并发 1、中转并发 1。先检查容器可用资源，每个槽按协议最多用 2 CPU、8 GiB 内存。一次启动一个实验只允许一个调度进程。
5. 评审使用同一份匿名材料，含自评，每位裁判三轮。未作答的四项固定记 0，排名计入、区分度排除。缺档或基础设施错误阻断完成，未收齐评审的裁判不排名。每位裁判独立计算逐项中位数再取并列平均名次。报告同时给出剔除双方作者后的共同裁判意见。
6. 正式发布前复核匿名性、原题语义、争议判分和潜在突破。原始数据库、草稿、回执及身份映射留在本机。报告不会自动上传，也不会写入历史榜单。

## 运行与恢复

每个 `.runtime/campaigns/<id>/` 独立保存 `plan.lock.json`、`state.sqlite`、`events.jsonl`、`solve/`、`verify/`、`blind/`、`inventory.json`、`reviews/` 和 `reports/`。数据库是事务记录，事件日志由它导出。未到达相应阶段的目录不会提前创建。状态命令只读，可在运行中查询。

创建空的 `STOP` 文件可以停止新请求。停止期间不消耗研究时间。已发请求如正常返回，计入该次请求的往返时间并保留答复。排除故障并核对未决请求后移除 `STOP`，按原参数续跑。续跑使用同一冻结目录，已收到的答复直接回读。校验失败的评审只有显式指定 `--retry-invalid` 才补测，每位次最多两次请求。供应商连接异常时自动停止，未决请求不会重发。先核对供应商账单，只有确认未执行的才能使用 `reconcile`，参数为实验目录、`--request-id` 和 `--evidence`。证据文件需包含对应的 `request_digest`、非空的 `reference` 和 `outcome=confirmed_not_executed`。证据由操作者负责核实，程序不自动查询供应商。已扣费但未能恢复结果时保留缺测，不能以零分或自动重跑代替。

`reports/report.md` 用于阅读，`reports/report.json` 保留三轮原分、排名和稳定性。具体理由见 `reviews/<review-id>/<attempt>.json`。冻结配置变动或答卷哈希异常会拒绝继续派发。
