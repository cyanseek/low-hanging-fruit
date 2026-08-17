# Structured output and run artifact contract

Return only the JSON object requested by the host when an output Schema is
present. Do not wrap it in Markdown. Stable fields reject unknown additions.

## Top-level output

Provide:

- `schema_version`: `1.0.0`;
- the original `query`, inferred `modes`, and BCP-47-like `language`;
- `best_next_step`, `why_now`, `success_artifact`,
  `verification_summary`, and `largest_uncertainty`;
- `opportunities`: 1–7 complete cards, normally 3–7;
- normalized `sources`;
- one bilingual `campaign`;
- the real `pilot` outcome, even when negative;
- optional `replay_cards`, `assumptions`, and `limitations`.

## Opportunity card

Every card needs bilingual titles and summaries, domain, modes, exact target,
parent boundary, importance, why now, success artifact, AI-fit reason, AI failure
modes, verification plan, five separate 1–5 difficulty/burden/ambiguity/pressure
axes, five 0–100 ranking inputs, recomputed `lhf_rank`, score breakdown and
rationale, conservative current status, uncertainties, source IDs, and next
step.

Use the default weights: impact 0.30, AI fit 0.25, verifiability 0.25, timing
0.10, understandability 0.10. Round the weighted sum to two decimals. This is a
priority heuristic, not a probability.

## Sources

Each source needs a stable ID, title, URL, source type, authors, timezone-aware
published/retrieved timestamps when known, primary-source flag, short snippet,
identifier, supported claim IDs, 0–1 confidence, SHA-256 content hash, and safe
metadata as explicit `key`/`value` entries. Every source ID referenced by a card
must exist. Do not emit an object with arbitrary metadata keys.

## Campaign

Include the canonical problem, success contract, confirmed facts, non-success
variants, allowed method freedom, evidence requirements, output contract,
verification methods, and complete Chinese and English prompts.

## Replay

When applicable include the original problem, first public timestamp, solution
type, credibility, known method families, source IDs, information exposure,
alternative routes, method relationship, follow-ons, and unconfirmed items.

## Claim states

Use only: `unverified`, `sanity_checked`, `mechanically_verified`,
`independently_reproduced`, `statement_matched`, `novelty_review_pending`,
`expert_review_pending`, or `rejected`. Never emit a `solved` boolean.

## Files

When the host asks the Skill to write a run bundle, create `report.md`,
`report.html`, `opportunities.json`, `sources.json`, `source-snapshots.json`,
`campaign.zh-CN.md`,
`campaign.en.md`, `pilot.md`, `verification-plan.md`,
`verification-records.json`, `agent-output.json`, `codex-last-message.md`,
`codex-stderr.log`, `golden-eval.json`, and `run-manifest.json`. The CLI or MCP
host normally produces source snapshots, renders and hashes the package, and
runs the golden gates from the structured response. Do not overwrite or invent
host-owned bridge logs, independent audit evidence, or golden results.
