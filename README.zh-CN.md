# Low-Hanging Fruit

**发现 AI 下一步最可能解决并验证的高影响研究问题。**

**简体中文** · [English](README.md)

[![CI](https://github.com/cyanseek/low-hanging-fruit/actions/workflows/ci.yml/badge.svg)](https://github.com/cyanseek/low-hanging-fruit/actions/workflows/ci.yml)

多数科研 Agent 从“你已经有一个想法”之后开始。

Low-Hanging Fruit 提前一步，从发现值得做的问题开始。

它把一句话转化为数学与 LLM 研究中经过排序、带证据链接的具体机会，对最强候选做一次
有界探查，并生成可审计的验证方案。既可作为 Codex Agent Skill 使用，也可通过本地
`lhf` CLI 运行。

> **Alpha：**这是科研优先级工具，不是自动突破声明器。LHF Rank 是透明的优先级启发式，
> 不是经校准的成功概率。

## 20 秒快速开始

在 Codex 中直接使用仓库 Skill：

```text
$low-hanging-fruit 帮我自动找到当前最值得让 AI 攻克、结果能够验证、我也能看懂的研究低垂果实，并直接调查最好的一个。
```

也可以安装本地 CLI，生成完全离线的报告包：

```bash
uv sync --all-extras --dev
uv run lhf demo --output-dir .tmp/demo
uv run lhf validate .tmp/demo
uv run lhf eval .tmp/demo
```

使用现有 Codex 登录进行一次结构化真实运行：

```bash
uv run lhf "找出我能理解且可验证的科研低垂果实"
```

推荐路径不需要 `OPENAI_API_KEY`。

## 你会得到什么

每次完整运行都会产生可携带的报告包：

```text
report.md                    决策优先的 Markdown 报告
report.html                  自包含响应式报告
opportunities.json           排序后的机会卡
sources.json                 规范化来源账本
source-snapshots.json        有界独立来源定位审计
campaign.zh-CN.md            中文研究 Campaign
campaign.en.md               英文研究 Campaign
pilot.md                     有界探查及真实结果
verification-plan.md         正确性/对题性/新颖性检查
verification-records.json    机器验证账本
agent-output.json            已校验的 Agent 结构化输出
codex-last-message.md        Codex 原始最终消息
codex-stderr.log             已脱敏的桥接诊断日志
golden-eval.json             确定性验收门槛报告
run-manifest.json            版本、降级与产物哈希
```

离线 Demo 同时包含数学、Replay 和 LLM 机会，以及一个被精确验证器拒绝的故意损坏整数
证书。合成示例均明确标为 synthetic，不会伪装成当前真实开放问题。

### 离线终端示例

```text
$ lhf demo --output-dir .tmp/demo --json
{"run_dir":".tmp/demo","valid":true,"sources":3,"golden_score":100.0,"report":".tmp/demo/report.md"}

$ lhf validate .tmp/demo --json
{"valid":true,"errors":[],"run_dir":".tmp/demo"}

$ lhf eval .tmp/demo --json
{"run_dir":".tmp/demo","profile":"research-decision-package-v1","score":100.0,"passed":true,"hard_gate_failures":[]}
```

## 核心工作流

```text
一句请求
  -> Discover / Inspect / Replay / Expand / Verify
  -> 来源核验与机会规范化
  -> 透明 LHF Rank 与相互独立的难度轴
  -> 有界探查与确定性检查
  -> 双语 Campaign + Markdown/HTML + 证据账本
```

Low-Hanging Fruit 对影响力、AI 结构适配度、可验证性、时机和可理解度排序；同时独立展示
发现难度、验证难度、背景负担、文献歧义和竞争压力。

## Codex Skill

仓库级 Skill 位于 `.agents/skills/low-hanging-fruit/`。真实运行前，CLI 会幂等安装包内
副本，但不会修改 Codex 全局配置。

```bash
uv run lhf install-skill
uv run lhf skill-status
uv run lhf uninstall-skill
```

Skill 会从一句话推断工作模式，使用宿主工具收集当前证据，在证据足够时给出 3–7 个强候选，
并对第一名做一次有界探查。没有明确授权时，它不会发布、联系专家或宣布新发现。

## CLI

```text
lhf "<自然语言请求>" [--dry-run] [--json]
lhf run "<自然语言请求>"
lhf demo
lhf doctor
lhf install-skill | uninstall-skill | skill-status
lhf validate <run-dir>
lhf audit <run-dir>
lhf eval [run-dir]
lhf render <run-dir>
lhf version
```

常用选项包括 `--output-dir`、`--dry-run`、`--no-install-skill`、`--timeout` 和
`--json`。dry run 会写出计划使用的 Prompt、Schema 和安全参数列表，但不会启动 Codex，
也不会修改用户 Skill 目录。

`lhf audit` 会安全重抓来源定位并重建证据包；`lhf eval <run-dir>` 对单个运行评分，省略
目录时会执行五个带标签的离线正/负对照。若 Codex 未安装或未登录，`demo`、`validate`、
`eval` 和 `render` 仍可离线运行。

## 范围与边界

Low-Hanging Fruit 是下列系统的补充，而不是替代：

- 相比通用网页研究 Agent，它更上游地选择研究机会；
- 相比自动实验循环，它先固定精确目标与证据门槛；
- 相比定理证明器、证明助手和 QED 类系统，它负责把候选包装给确定性验证器；
- 相比开放问题数据库，它把条目转为有边界、可执行的机会，并核查当前状态。

它不会自动写完整论文，不执行论文或外部仓库中的任意脚本，也不会把社区帖子直接当作问题
仍开放或已解决的最终证据。

## 信任、声明与隐私

正确性、对题性和新颖性分别记录。状态从 `unverified`、`sanity_checked` 到
`mechanically_verified`，并显式区分待审和拒绝。使用“证明、证伪、解决、首次发现”等词
之前请阅读 [CLAIM_POLICY.md](CLAIM_POLICY.md)。

运行和缓存默认只保存在本地，不含遥测。桥接器不读取或复制 Codex 认证文件，日志会脱敏，
HTTP 有超时，子进程使用参数列表并采用 `workspace-write`，绝不使用
`danger-full-access`。威胁模型见 [SECURITY.md](SECURITY.md)。

## 架构

- **Agent Skill：**自主研究路由、证据收集、解释、Replay 与双语 Campaign。
- **确定性 Python Core：**严格 Pydantic 模型、已签入 JSON Schema、评分、来源规范化/缓存、
  验证、manifest 与报告。
- **Codex Bridge：**能力探测后的 `codex exec`、结构化输出、安全沙箱、超时/Ctrl-C 与完整本地
  运行元数据。
- **Plugin + MCP Bridge：**Skill 负责研究推理，本地 stdio 工具负责安全落盘、来源快照、精确
  检查、完整性验证与黄金评估，供 Codex/插件界面调用。

公开来源适配器使用 arXiv、OpenAlex、Crossref、Stack Exchange 与 GitHub 官方 API。单个
来源失败会被记录为降级，不会让整个研究运行中止；测试使用静态 Fixture，不依赖实时网络。

## 开发

支持 Python 3.11+。推荐 `uv`，同时兼容标准 `venv` + `pip`。

```bash
make setup
make lint
make test
make demo
make build
```

不使用 Make 时：

```bash
uv sync --all-extras --dev
uv run ruff format --check . && uv run ruff check . && uv run mypy src
uv run pytest -q && uv build
```

没有 uv 时，仓库 Skill 仍可直接工作；CLI 可使用标准虚拟环境安装：

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"  # Windows: .venv\Scripts\python
```

参见 [CONTRIBUTING.md](CONTRIBUTING.md)、[ROADMAP.md](ROADMAP.md) 和
[SECURITY.md](SECURITY.md)。Roadmap 描述未来工作，不代表当前能力。

## 许可证

Apache-2.0，见 [LICENSE](LICENSE)。
