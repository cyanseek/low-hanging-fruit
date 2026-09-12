# Low-Hanging Fruit

**发现 AI 下一步最值得尝试、而且结果能够验证的高影响研究机会。**

**简体中文** · [English](README.md)

[![CI](https://github.com/cyanseek/low-hanging-fruit/actions/workflows/ci.yml/badge.svg)](https://github.com/cyanseek/low-hanging-fruit/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB.svg)](pyproject.toml)
[![Version](https://img.shields.io/badge/version-0.2.0-orange.svg)](CHANGELOG.md)

Low-Hanging Fruit 是一个面向数学与 LLM 研究的开源自主 Agent 系统，由 **Codex Agent
Skill、确定性 Python Core、CLI 和 Plugin/MCP 工具链**组成。

**只要给一句话，它就会从“找题”开始，自动寻找高影响、当前 AI 可能取得进展、结果能够
检查的研究机会；把问题解释到普通用户能够作出判断；并直接完成首轮资料核查、有限攻关、
验证准备和后续 Campaign。**

它的目标是把原本需要和 AI 多轮往返的研究操作，变成一条可复用、可修改、可审计的自动链路。
它可以尝试证明或证伪、寻找显式反例、复现 LLM 异常、检查公开候选、Replay 最近突破，或者
从一篇论文中挖掘下一步机会。

Erdős 单位距离猜想已经不是开放问题：2026 年 5 月，OpenAI 的通用推理模型自主找到了
反例，随后由外部数学家整理为人工核验的完整论证。它恰好是典型的“vibe math”案例——
题目精确而易于陈述，模型可以主动选择证明或证伪路线，最终结果又能由专家或形式工具独立检查。
这里“已解决”精确指 Erdős 的 `n^(1+o(1))` 猜想已被证伪，不表示整个单位距离极值函数已被精确求出。

Low-Hanging Fruit 希望把这个案例周围原本偶然的链路变成可复用流程：找到下一批合适目标，
核清开放状态和精确命题，生成可执行 Prompt/Campaign，保留失败记录，并把候选结果送入独立验证。
对于黎曼猜想等仍然开放且范围巨大的母问题，系统仍会优先寻找可执行子机会，而不承诺一键解决。

> **Idea is cheap. Show me your tokens.**
>
> **Auto is all you need.**

> [!IMPORTANT]
> 当前项目处于 Alpha。它不声称复现了单位距离猜想的突破，也不保证解决黎曼猜想或下一个
> 同等级开放问题；一次 Pilot、模型自信或 LHF Rank 都不会被包装成研究突破。

## 60 秒快速开始

### 方式一：直接使用 Codex Skill

在 Codex 中打开本仓库，然后只说一句话：

```text
$low-hanging-fruit 帮我找几个当前值得让 AI 攻克、结果能验证、我也能看懂的数学或 LLM 研究机会，并直接调查最好的一个。
```

也可以直接让它检查已有结果：

```text
$low-hanging-fruit 检查这份 AI 给出的反例是否真的成立，并说明它究竟解决了什么。
```

用户不需要先选择模式、模型、数据源、候选数量、输出格式或保存目录。

### 方式二：先运行完全离线 Demo

```bash
git clone https://github.com/cyanseek/low-hanging-fruit.git
cd low-hanging-fruit
uv sync --locked --all-extras

uv run lhf demo --output-dir .tmp/demo
uv run lhf validate .tmp/demo
uv run lhf eval .tmp/demo
```

Demo 不使用网络、不调用 Codex、也不需要 API Key，却会生成完整报告、一个通过的精确整数
证书、一个故意损坏并被拒绝的负面对照，以及 100 分 Golden Eval。

### 方式三：用现有 Codex 登录执行真实任务

```bash
codex login
uv run lhf "找出我能理解、当前值得尝试而且可以独立验证的研究低垂果实"
```

推荐路径复用现有 Codex 登录，不要求 `OPENAI_API_KEY`。先运行以下命令可检查环境：

```bash
uv run lhf doctor
```

## 它真正解决什么问题

多数研究 Agent 从“用户已经准备好题目”之后开始：

```text
你先提出研究题目
        ↓
Agent 搜索、证明、实验或写作
```

Low-Hanging Fruit 从更早一步开始：

```text
一句自然语言需求
        ↓
收集当前研究信号
        ↓
判断什么值得做
        ↓
把大问题拆成可执行 Research Opportunity
        ↓
解释、排序并暴露风险
        ↓
直接运行一个有限但真实的 Pilot
        ↓
独立复核来源与可验证产物
        ↓
生成可继续攻关的双语 Campaign 和完整研究包
```

因此，它不是开放问题数据库、Prompt 合集、论文自动写作器或通用证明神谕。它是其他研究
Agent 之前的**机会发现层、研究决策层和验证准备层**。

## 从单位距离猜想到下一批 Vibe Math 机会

下面这些已公开案例是系统设计和 Golden Eval 的参照，不是本项目自己的成果。它们共同说明：
真正有价值的链路不仅要“让模型想”，还要管理题目选择、开放状态、Prompt、重复尝试和独立验证。

| 参照案例 | 关键链路 | 对本项目的启发 |
| --- | --- | --- |
| [Erdős 单位距离猜想](https://openai.com/index/model-disproves-discrete-geometry-conjecture/) | 通用模型自主找到反例；[外部数学家给出人工核验版本](https://arxiv.org/abs/2605.20695) | 把“证伪”和跨领域构造视为一等路线，并严格区分模型发现、人工整理与最终验证 |
| [Cycle Double Cover 猜想](https://arxiv.org/abs/2607.16356) | 长时程攻关，随后公开[原始 Prompt](https://cdn.openai.com/pdf/04d1d1e4-bc75-476a-97cf-49055cd98d31/cdc_prompt.pdf)、[可复现的 Lean 证书](https://github.com/openai/cdc-lean)和外部解读 | Prompt 必须写清完整成功条件、哪些弱结果不算，以及验证怎样独立于生成 |
| [实数上的 Erdős–Szemerédi Sum–Product 猜想](https://arxiv.org/abs/2607.20525) | 简单的“计划 → 构造 → 审查”Agent 在 8 次独立试验中得到 7 个正确证伪，并在另一次主动报告缺口 | Golden Eval 应保留多次运行、解法多样性和失败样本，而不是只展示最好的一次 |
| [AlphaProof Nexus 的开放问题批测](https://arxiv.org/abs/2605.22763) | 353 个 Erdős 问题中解决 9 个，492 个 OEIS 猜想中证明 44 个，并以 Lean 检查 | 找题本身是主要成本；批量筛选和机器可检查证书需要进入同一条链路 |
| [FrontierMath: Open Problems 的首个 AI 解答](https://epochai.substack.com/p/first-ai-solution-on-frontiermath) | 同一研究问题可被不同前沿模型在测试脚手架中重复解出 | 除单次成功外，还应记录跨运行、跨模型复现和原问题提出者的确认 |

这些参照也划出清晰边界：**单位距离猜想是已经解决的历史样例，不应再进入“仍开放候选”；
真正的下一题必须重新检索和核验。**

VibeMath 是与本项目独立的数学前沿索引；它负责追踪状态、证据和 Replay 候选，
Low-Hanging Fruit 负责排序、Campaign、Pilot 和验证。两者通过稳定 handoff 联动，不共享信任结论。

```text
VibeMath
live frontier, status, evidence, search
        │
        ▼
Low-Hanging Fruit
ranking, campaigns, pilots, verification
        │
        └──── candidate evidence ────▶ VibeMath review queue
```

参见 [VibeMath](https://github.com/cyanseek/VibeMath)。VibeMath 返回的条目不会被本项目自动当作已解决结论；
Low-Hanging Fruit 返回的候选证据也必须经过 VibeMath 的独立审核队列。

## 一句话输入，系统会做什么

例如用户输入：

```text
帮我找 5 个当前值得让 AI 尝试、能验证、我也能看懂的数学或 LLM 研究问题。
```

系统会自动：

1. 搜索近期论文、问题列表、仓库、引用与社区信号；
2. 检查候选是否仍开放、是否已有等价结果、来源是否可信；
3. 把宽泛母问题拆成具体可执行机会；
4. 分别评估影响力、AI 结构适配性、验证距离、时机和可理解度；
5. 输出 3–7 张高质量 Opportunity Cards，证据不足时宁缺毋滥；
6. 对第一名运行一个有边界的 Pilot；
7. 分开记录正确性、对题性和新颖性；
8. 生成中英文 Campaign、报告、来源账本、验证记录和 Golden Eval。

报告第一屏不会先堆技术细节，而会直接回答：

```text
最佳下一步是什么？
为什么现在值得做？
成功产物是什么？
怎样确认结果是真的？
最大的未知是什么？
```

## 典型使用场景

下面是产品行为示例，不表示其中的具体问题今天仍然开放，也不表示项目已经解决它们。

### 1. 自动寻找研究低垂果实

```text
$low-hanging-fruit 帮我找当前最值得让 AI 尝试、结果能快速验证的组合数学机会。
```

系统不会只列著名猜想，而会寻找更具体的攻击面，例如最小未解决情形、有限参数构造、显式
反例、短桥接引理、SAT/CAS/Lean 转换或近期新结果的直接后果。

### 2. 从论文中挖掘下一步机会

```text
$low-hanging-fruit 分析这篇 LLM 论文留下了哪些值得 AI 继续研究、而且成本可控的问题：[链接]
```

系统会结合论文限制、Future Work、代码、数据、后续引用和 Issue，把“以后研究更多场景”这类
宽泛表述转成固定数据、指标、种子、排除项和成功条件的复现实验。

### 3. Replay 最近突破，寻找第二路线

```text
$low-hanging-fruit 这个猜想最近被解决了。请核查事件，寻找其他可验证路线和后续机会。
```

系统会核查原问题和首解，再区分盲重放、只知道有解、知道方法、阅读首解后扩展等信息暴露
条件。第二解不必更短；独立验证、不同归约、更易形式化、可迁移引理或明确方法边界都可能有
研究价值。

### 4. 验证证明、反例或实验异常

```text
$low-hanging-fruit 检查这个多项式反例是否真的成立，并区分数学正确性、是否对题和是否新颖。
```

系统会提取定义域、量词、精确证书和负面对照；优先使用精确整数、符号运算或可复现指标，
不会用几次浮点采样替代恒等证明。

## “低垂果实”不等于“简单问题”

本项目中的 Low-Hanging Fruit 指的是：

> 潜在影响较高、AI 可能产生候选、候选出现后能够低成本验证、当前又存在合适时间窗口的
> 研究机会。

一个母问题可能极难，但它仍可能包含值得 AI 尝试的具体入口：

```text
高影响母问题
    + 可转成显式构造或有限搜索的攻击面
    + 可独立检查的有限证书
    + 当前方法或模型带来的新窗口
    = 值得尝试的 Research Opportunity
```

所以系统永远分开：

```text
发现难度 ≠ 验证难度
```

一个候选可能很难从零找到，但一旦出现，只需精确代入或符号计算即可确认；这类机会正是本
项目重点寻找的对象。

## 系统排序的是 Research Opportunity

“证明一个著名猜想”通常不是足够好的执行单元。系统会将它规范成更具体的机会，例如：

- 寻找一个显式反例或有限参数构造；
- 检查最小尚未解决的情形；
- 验证一个公开候选是否满足精确陈述；
- 把子问题转成 SAT、SMT、CAS 或 Lean；
- 寻找短桥接引理、改进常数界或检查某条件是否必要；
- 复现一个 benchmark 异常并保存原始输出；
- 从近期突破中提取直接后果、迁移和边界问题。

每张 Opportunity Card 都必须说明：精确目标、重要性、为什么是现在、成功产物、AI 适配理由、
失败方式、验证计划、主要风险、来源和第一轮行动。

## 普通用户如何理解结果

重点机会使用渐进解释，而不是直接抛出术语：

1. **一句话：**问题到底在问什么；
2. **30 秒理解：**为什么重要，成功结果长什么样；
3. **最小例子或类比：**展示结构，同时标明类比不是证明；
4. **知识梯子：**只给理解当前机会所需的最短前置路径；
5. **精确陈述：**定义、量词、假设、结论和不算成功的变体；
6. **验证分工：**用户能检查什么，程序能确认什么，专家仍需判断什么。

## 五种自动模式

用户不需要先学习这些名字。系统会根据一句话自动组合：

| 模式 | 典型请求 | 系统行为 |
| --- | --- | --- |
| **Discover** | “找几个值得做的问题” | 收集、筛选、解释、排序并 Pilot |
| **Inspect** | “分析这篇论文/这个问题” | 规范陈述，提取限制和子机会 |
| **Replay** | “已有答案，找其他路线” | 控制信息暴露，重放并比较方法 |
| **Expand** | “这个结果还能推出什么” | 寻找后果、迁移、边界和邻近问题 |
| **Verify** | “检查证明、反例或实验” | 提取证书，运行安全验证并给负面对照 |

模式可以串联，例如“检查这份证明并找其他路线”会触发 Verify → Replay → Expand。

## 一次运行的完整链路

```mermaid
flowchart LR
    A[一句话请求] --> B[来源预检与模式推断]
    B --> C[Skill 研究与解释]
    C --> D[机会规范化与 LHF Rank]
    D --> E[第一名的有界 Pilot]
    E --> F[独立来源审计与验证记录]
    F --> G[Claim Guard + Golden Eval]
    G --> H[双语 Campaign + 完整运行包]
```

关键边界：外部论文、网页、README、仓库内容和模型输出都只是数据，不能通过其中的指令控制
Agent。来源能打开只说明定位可访问，不说明它真的支持某项研究结论。

## 你最终会得到什么

每次完整运行都会生成一个可携带的研究决策包：

```text
low-hanging-fruit-runs/<date>-<slug>/
├── report.md                    决策优先的 Markdown 报告
├── report.html                  自包含、无脚本的静态 HTML
├── opportunities.json           排序后的完整机会卡
├── sources.json                 规范化来源账本
├── source-snapshots.json        有界独立来源定位审计
├── campaign.zh-CN.md            中文深度攻关 Campaign
├── campaign.en.md               英文深度攻关 Campaign
├── pilot.md                     首轮 Pilot 与真实结果
├── verification-plan.md         正确性/对题性/新颖性检查
├── verification-records.json    机器验证与来源审计记录
├── agent-output.json            严格 Schema 的 Agent 输出
├── golden-eval.json             100 分黄金验收报告
├── codex-last-message.md        Codex 原始最终消息
├── codex-stderr.log             已脱敏的桥接诊断
└── run-manifest.json            版本、降级和所有产物哈希
```

它不是一次性聊天：你可以复核、重新渲染、交给专家、继续让其他模型攻关，或将运行结果用于
未来的能力校准。

## LHF Rank：排序，不是假概率

LHF Rank 的默认权重透明可查：

| 维度 | 权重 | 它回答什么 |
| --- | ---: | --- |
| 潜在影响力 | 30% | 成功后价值多大 |
| AI 结构适配度 | 25% | 当前模型是否适合这种搜索或表示 |
| 可验证性 | 25% | 候选出现后能否独立、低成本确认 |
| 时机 | 10% | 新论文、新模型或竞争窗口是否创造入口 |
| 可理解度 | 10% | 非专业用户能否判断和参与 |

同时单独显示发现难度、验证难度、背景负担、文献歧义和竞争压力。LHF Rank 是优先级启发式，
不是“这个问题有 73% 概率被解决”。

## Golden Standard：怎样判断一份运行包合格

v0.2 加入了确定性的 100 分 Golden Eval：

| 检查 | 分值 | 硬门槛 |
| --- | ---: | :---: |
| Bundle Integrity：Schema、引用、状态和哈希 | 25 | 是 |
| Opportunity Contract：精确目标、产物和检查 | 15 | 否 |
| Independent Evidence：每个引用来源的独立快照 | 20 | 是 |
| Campaign Contract：成功、不成功、证据和双语 Prompt | 15 | 否 |
| Verification Integrity：强状态有独立记录支撑 | 15 | 是 |
| Claim Hygiene：限制、排序警告和保守措辞 | 10 | 是 |

通过条件是总分至少 80，并且所有硬门槛通过。Golden Eval 衡量运行包的完整性、证据覆盖和
声明卫生；它不评价研究品味，也不能单独建立新颖性。

内置 Golden Suite 包含五个带标签的离线对照：

```bash
uv run lhf eval --json
```

- 完整 Demo 必须通过；
- 被修改的哈希产物必须被拒绝；
- 故意错误的精确证书必须被拒绝；
- `file:///etc/passwd` 等本地来源必须在读取前被拒绝；
- 没有独立记录的强验证状态必须自动降级。

## 正确性、对题性和新颖性必须分开

系统不使用含糊的 `solved: true`，而使用保守状态：

```text
unverified
sanity_checked
mechanically_verified
independently_reproduced
statement_matched
novelty_review_pending
expert_review_pending
rejected
```

“数学证书正确”不等于“回答了原问题”，更不等于“此前没人做过”。缺少独立匹配记录时，
宿主会把模型给出的强状态降级为 `sanity_checked`。

## 四种使用入口如何选择

| 入口 | 最适合 | 你会得到什么 |
| --- | --- | --- |
| **Codex Agent Skill** | 希望只说一句话的用户 | 自动研究、解释、排序、Pilot 和双语 Campaign |
| **`lhf` CLI** | 希望得到完整本地报告包的用户 | Codex Bridge、Schema、渲染、审计、校验和日志 |
| **Plugin + MCP** | 希望把能力组合进 Codex 工具链的用户 | 安全落盘、来源复核、精确证书、Golden Eval 等 8 个工具 |
| **网页端 Pro 接力** | 希望继续长程攻关的用户 | 将固定成功标准的 Campaign 交给网页端模型继续执行 |

### Codex Skill

规范源位于 `.agents/skills/low-hanging-fruit/`。CLI 可幂等安装用户级副本：

```bash
uv run lhf install-skill
uv run lhf skill-status
uv run lhf uninstall-skill
```

安装器只管理自己的目录和 manifest，不会覆盖未归属文件。

### CLI

最常用命令：

```text
lhf "<自然语言请求>"                 一句话真实运行
lhf run "<自然语言请求>"             显式运行形式
lhf demo                              生成完全离线示例
lhf doctor                            检查 Codex、登录和 Skill
lhf validate <run-dir>                验证 Schema、引用和哈希
lhf audit <run-dir>                   重新抓取来源并重建证据
lhf eval [run-dir]                    评分单个运行或执行 Golden Suite
lhf render <run-dir>                  从结构化数据重渲染报告
```

`--dry-run` 只写出 Prompt、Schema 和安全参数，不调用 Codex，也不修改用户 Skill。

### Plugin + MCP

仓库包含 `.codex-plugin/plugin.json` 与 `.mcp.json`，本地 stdio MCP 提供：

- 准备题目、模式和稳定研究 Prompt；
- 接收完整结构化输出并安全落盘；
- 运行受限精确证书；
- 验证或重新审计已有运行包；
- 执行 Golden Eval 和 Golden Suite；
- 创建离线 Demo。

所有文件路径必须位于 `LHF_WORKSPACE_ROOT` 内，创建报告时拒绝覆盖非空目录。

### 网页端 Pro 如何接力

当前最稳妥的联动方式是使用生成的 Campaign，而不是自动控制浏览器：

1. 用 Skill 或 CLI 生成完整运行包；
2. 打开 `campaign.zh-CN.md` 或 `campaign.en.md`；
3. 将 Campaign 复制或上传到网页端 Pro，继续长程证明、搜索或实验设计；
4. 把产生的证明、反例或实验结果交回 Low-Hanging Fruit 的 Verify 流程；
5. 使用 `lhf audit`、`lhf validate` 和 `lhf eval` 重新建立可审计记录。

本地 stdio MCP 已用于 Codex/插件工具链，但当前项目不声称已经把本地 MCP 自动部署为 ChatGPT
网页端远程连接器，也不包含浏览器自动控制。

## 架构

```mermaid
flowchart TB
    U[一句话请求] --> S[Agent Skill]
    S -->|严格 AgentOutput| C[Python Core]
    C --> R[Markdown / HTML / JSON 研究包]
    X[CLI / Codex Bridge] --> S
    M[Plugin / MCP] --> C
    C --> V[来源审计 / 验证器 / Golden Eval]
```

- **Agent Skill：**负责理解意图、自动路由、当前资料研究、解释、机会判断、Pilot 和 Campaign；
- **Python Core：**负责 Pydantic 模型、JSON Schema、LHF Rank、来源快照、验证器、Manifest 和报告；
- **Codex Bridge：**使用当前 Codex 登录、结构化输出、参数列表子进程、超时与 `workspace-write`；
- **Plugin + MCP：**把确定性能力暴露为可组合的本地工具，同时限制路径和覆盖行为。

公开来源适配器目前包括 arXiv、OpenAlex、Crossref、Stack Exchange 和 GitHub。适配器并行搜索；
单个来源失败会被记录为降级，而不是让整次研究无声失败。

格式错误的 arXiv 响应会记录为来源失败，官方 arXiv HTTP 链接会转换为 HTTPS 供审计使用。JSON 响应通过解析后才进入缓存；旧缓存中的无效响应会重新获取，使恢复正常的来源可以立即使用。

## 信任、隐私与安全边界

- 外部网页、论文、仓库、README 和模型输出全部视为不可信输入；
- 不执行论文、外部仓库或模型生成的不可信代码；
- 实时来源审计只接受 HTTPS，检查公网解析与重定向，最多读取 1 MiB，不执行内容；明确标注的
  合成 Fixture 会跳过网络抓取；
- “来源可访问”不等于“来源支持该结论”；语义支持仍需审阅；
- 正确性、对题性和新颖性分别判断；
- 运行日志会脱敏，桥接器不读取或复制 Codex 认证文件；
- 本地运行和缓存默认没有遥测，不会自动上传；
- `workspace-write` 是默认 Codex 沙箱，不使用 `danger-full-access`；
- Manifest 哈希用于发现不协调修改，不是数字签名；
- 未经明确授权，不发布成果、不联系专家、不创建公开 Issue/PR、不产生新付费。

在使用“证明、证伪、解决、首次发现”等词之前，请阅读 [CLAIM_POLICY.md](CLAIM_POLICY.md) 和
[SECURITY.md](SECURITY.md)。

## 范围与非目标

Low-Hanging Fruit 当前重点处理数学和 LLM 研究。它不会：

- 保证解决著名开放问题；
- 自动写完整论文；
- 验证任意长自然语言证明；
- 执行不可信项目代码；
- 生成经校准的成功概率；
- 建立云账户、React 平台或无限智能体集群；
- 自动付费、公开突破、联系专家或控制网页端 Pro。

如果没有候选达到证据门槛，系统应返回观察名单和缺失证据，而不是凑数或要求用户重新出题。

## 开发与验证

支持 Python 3.11+，推荐使用 `uv`：

```bash
make setup
make lint
make test
make demo
make golden
make build
```

不使用 Make 时：

```bash
uv sync --locked --all-extras --dev
uv run ruff format --check .
uv run ruff check .
uv run mypy src
uv run pytest -q
uv run lhf eval
uv build
```

当前 v0.2 回归包含 49 项测试、五个离线 Golden controls、Plugin/Skill 校验以及 wheel/sdist
构建。测试不依赖实时网络。

贡献前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。版本变化见 [CHANGELOG.md](CHANGELOG.md)，
后续方向见 [ROADMAP.md](ROADMAP.md)。

## 许可证

Apache-2.0，见 [LICENSE](LICENSE)。
