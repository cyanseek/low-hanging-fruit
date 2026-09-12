# 结构化输出与运行产物契约

宿主提供输出 Schema 时，只返回 Schema 要求的 JSON 对象，不要包裹 Markdown。稳定字段拒绝
未知扩展。

## 顶层输出

需要提供：

- `schema_version`：`1.0.0`；
- 原始 `query`、推断的 `modes` 和类似 BCP-47 的 `language`；
- `best_next_step`、`why_now`、`success_artifact`、
  `verification_summary` 和 `largest_uncertainty`；
- `opportunities`：1–7 张完整机会卡，通常为 3–7 张；
- 规范化 `sources`；
- 一份双语 `campaign`；
- `pilot` 的真实结果，即使结果为负；
- 可选 `replay_cards`、`assumptions` 和 `limitations`。

## 机会卡

每张卡需要：双语标题与摘要、领域、模式、精确目标、母问题边界、重要性、为什么是现在、成功
产物、AI 适配理由、AI 失败方式、验证计划；五个相互独立的 1–5 难度/负担/歧义/压力轴；
五个 0–100 排序输入；重新计算的 `lhf_rank`；分项与理由；保守当前状态；不确定性、来源 ID
和下一步。

默认权重：影响力 0.30、AI 适配 0.25、可验证性 0.25、时机 0.10、可理解度 0.10。加权和
四舍五入到两位小数。这是优先级启发式，不是概率。

## 来源

每个来源需要稳定 ID、标题、URL、来源类型、作者、已知时带时区的发布/检索时间、是否一手
来源、短摘要、标识符、支持的声明 ID、0–1 置信度、SHA-256 内容哈希和安全元数据。机会卡
引用的每个来源 ID 都必须存在。元数据使用显式 `key`/`value` 条目列表，不要输出含任意键的
对象。

## Campaign

包含规范问题、成功合同、已确认事实、不算成功的变体、允许的方法自由、证据要求、输出契约、
验证方式，以及完整中文和英文 Prompt。

## Replay

适用时包含原问题、首个公开时间、解答类型、可信度、已知方法族、来源 ID、信息暴露等级、
替代路线、方法关系、后续机会和未确认信息。

## 声明状态

只能使用：`unverified`、`sanity_checked`、`mechanically_verified`、
`independently_reproduced`、`statement_matched`、`novelty_review_pending`、
`expert_review_pending` 或 `rejected`。不得输出 `solved` 布尔值。

## 文件

宿主要求 Skill 写运行包时，创建 `report.md`、`report.html`、`opportunities.json`、
`sources.json`、`source-snapshots.json`、`campaign.zh-CN.md`、`campaign.en.md`、`pilot.md`、
`verification-plan.md`、`verification-records.json`、`agent-output.json`、
`codex-last-message.md`、`codex-stderr.log`、`golden-eval.json` 和 `run-manifest.json`。
CLI 或 MCP 宿主通常根据结构化响应生成独立来源快照、渲染并哈希运行包、执行黄金门槛。
不要覆盖或虚构宿主管理的桥接日志、独立审计证据或黄金评估结果。
