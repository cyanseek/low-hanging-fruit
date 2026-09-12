# Low-Hanging Fruit

**Find high-impact research opportunities AI can attempt—and you can verify next.**

[简体中文](README.zh-CN.md) · **English**

[![CI](https://github.com/cyanseek/low-hanging-fruit/actions/workflows/ci.yml/badge.svg)](https://github.com/cyanseek/low-hanging-fruit/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB.svg)](pyproject.toml)
[![Version](https://img.shields.io/badge/version-0.2.0-orange.svg)](CHANGELOG.md)

Low-Hanging Fruit is an open-source autonomous agent system for mathematics and LLM research. It
combines a **Codex Agent Skill, deterministic Python core, CLI, and Plugin/MCP toolchain**.

**Give it one sentence. It starts before you already have an idea: it finds high-impact research
opportunities where current AI may make progress and the result can be checked, explains them well
enough for a non-specialist to decide, and performs the first round of investigation, bounded
attack, verification preparation, and Campaign design.**

Its purpose is to replace a long sequence of repetitive conversations with one reusable,
modifiable, auditable workflow. It can attempt proofs or disproofs, search for explicit
counterexamples, reproduce LLM anomalies, inspect public candidates, replay recent breakthroughs,
or mine a paper for the next executable opportunity.

The Erdős unit-distance conjecture is no longer open. In May 2026, a general-purpose OpenAI
reasoning model autonomously found a counterexample, which external mathematicians then distilled
into a complete, human-verified argument. It is a canonical “vibe math” case: the statement is
precise and easy to pose, the model can choose a proof or disproof route, and the result can be
checked independently by experts or formal tools.
Here, “solved” means specifically that Erdős's `n^(1+o(1))` conjecture was disproved; it does not
mean that the full extremal function for unit distances is now known exactly.

Low-Hanging Fruit aims to turn the otherwise accidental workflow around that case into a reusable
one: find the next suitable targets, verify their open status and exact statements, generate an
executable Prompt/Campaign, preserve failed attempts, and route candidate results into independent
verification. For still-open, very broad parent problems such as the Riemann hypothesis, it seeks
executable sub-opportunities rather than promising a one-click solution.

> **Idea is cheap. Show me your tokens.**
>
> **Auto is all you need.**

> [!IMPORTANT]
> This project is Alpha. It does not claim to have reproduced the unit-distance breakthrough or to
> guarantee a solution to the Riemann hypothesis or the next problem of comparable significance. A
> pilot, model confidence, or LHF Rank is never presented as a breakthrough.

## 60-second quickstart

### Option 1: use the Codex Skill directly

Open this repository in Codex and give it one instruction:

```text
$low-hanging-fruit Find research opportunities in mathematics or LLMs that are worth attempting now, verifiable, and understandable to me. Investigate the best one directly.
```

Or ask it to inspect an existing result:

```text
$low-hanging-fruit Check whether this AI-generated counterexample is valid and explain exactly what it would establish.
```

The user does not have to select a mode, model, data source, candidate count, output format, or run
directory first.

### Option 2: run the completely offline demo

```bash
git clone https://github.com/cyanseek/low-hanging-fruit.git
cd low-hanging-fruit
uv sync --locked --all-extras

uv run lhf demo --output-dir .tmp/demo
uv run lhf validate .tmp/demo
uv run lhf eval .tmp/demo
```

The demo uses no network, Codex, or API key. It still produces a complete report, one accepted
exact-integer certificate, one deliberately damaged negative control that is rejected, and a
100-point Golden Eval.

### Option 3: run a live task with your existing Codex login

```bash
codex login
uv run lhf "Find research opportunities I can understand, that are worth attempting now, and that can be independently verified"
```

The recommended path reuses the current Codex login and does not require `OPENAI_API_KEY`. Check the
environment first with:

```bash
uv run lhf doctor
```

## What problem does it solve?

Most research agents start after the user already has a topic:

```text
You supply a research question
        ↓
An agent searches, proves, experiments, or writes
```

Low-Hanging Fruit starts one step earlier:

```text
One natural-language request
        ↓
Collect current research signals
        ↓
Decide what is worth doing
        ↓
Turn large problems into executable Research Opportunities
        ↓
Explain, rank, and expose the risks
        ↓
Run one bounded but real pilot
        ↓
Independently audit sources and checkable artifacts
        ↓
Produce a bilingual Campaign and complete research package
```

It is not an open-problem database, prompt collection, automatic paper writer, or universal proof
oracle. It is the **opportunity-discovery, research-decision, and verification-preparation layer**
upstream of other research agents.

## From the unit-distance conjecture to the next vibe-math opportunities

The public cases below are design and Golden Eval references, not results of this project. Together
they show that a useful workflow must manage problem selection, open-status checks, prompts,
repeated attempts, and independent verification—not merely ask a model to think.

| Reference case | Key workflow | Design lesson for this project |
| --- | --- | --- |
| [Erdős unit-distance conjecture](https://openai.com/index/model-disproves-discrete-geometry-conjecture/) | A general model autonomously found a counterexample; [external mathematicians produced a human-verified account](https://arxiv.org/abs/2605.20695) | Treat disproof and cross-field constructions as first-class routes, while separating model discovery, human exposition, and verification |
| [Cycle Double Cover conjecture](https://arxiv.org/abs/2607.16356) | Long-horizon attack followed by a public [original prompt](https://cdn.openai.com/pdf/04d1d1e4-bc75-476a-97cf-49055cd98d31/cdc_prompt.pdf), [reproducible Lean certificate](https://github.com/openai/cdc-lean), and external expositions | Prompts need an exact completion bar, explicit non-results, and verification independent from generation |
| [Erdős–Szemerédi sum-product conjecture over the reals](https://arxiv.org/abs/2607.20525) | A simple plan → construct → review agent produced correct disproofs in 7 of 8 independent trials and flagged a gap in the other | Golden Eval should preserve repeated runs, solution diversity, and failures rather than showcase only the best run |
| [AlphaProof Nexus open-problem evaluation](https://arxiv.org/abs/2605.22763) | It resolved 9 of 353 Erdős problems and proved 44 of 492 OEIS conjectures, with Lean checking | Problem discovery is a major cost; batch screening and machine-checkable certificates belong in one workflow |
| [First AI solution in FrontierMath: Open Problems](https://epochai.substack.com/p/first-ai-solution-on-frontiermath) | Different frontier models reproduced a solution to the same research problem in an evaluation scaffold | Record cross-run and cross-model replication plus confirmation from the original problem author |

These references also set a hard boundary: **the unit-distance conjecture is a solved historical
case, so it must not re-enter the “still open” candidate pool; every next target needs a fresh status
check.**

VibeMath is an independent mathematics-frontier index. It tracks status, evidence, and replay
candidates; Low-Hanging Fruit handles ranking, Campaigns, pilots, and verification. They interoperate
through a stable handoff without sharing trust conclusions.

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

See [VibeMath](https://github.com/cyanseek/VibeMath). A VibeMath record is never automatically
treated as a solved result here, and candidate evidence returned by Low-Hanging Fruit must enter
VibeMath's independent review queue.

## One input: what happens next?

Suppose the user asks:

```text
Find five mathematics or LLM research problems worth attempting with AI now, whose results I can understand and verify.
```

The system automatically:

1. searches recent papers, problem lists, repositories, citations, and community signals;
2. checks whether candidates are still open, already have equivalent results, and have credible sources;
3. converts broad parent problems into concrete, executable opportunities;
4. separately assesses impact, AI structural fit, verification distance, timing, and clarity;
5. returns 3–7 strong Opportunity Cards when the evidence supports them, without padding;
6. runs a bounded pilot on the leader;
7. keeps correctness, statement match, and novelty separate;
8. produces bilingual Campaigns, reports, source ledgers, verification records, and a Golden Eval.

The first screen answers decisions before implementation details:

```text
What is the best next move?
Why is it worth doing now?
What exact artifact would count as success?
How would we know the result is real?
What is the largest remaining uncertainty?
```

## Representative use cases

These examples describe product behavior. They do not claim that a named problem remains open today
or that this project has solved it.

### 1. Discover research low-hanging fruit

```text
$low-hanging-fruit Find current combinatorics opportunities that are worth an AI attempt and quick to verify.
```

Instead of listing only famous conjectures, the system searches for concrete attack surfaces:
smallest unresolved cases, finite constructions, explicit counterexamples, short bridge lemmas,
SAT/CAS/Lean encodings, or direct consequences of recent results.

### 2. Mine a paper for its next opportunities

```text
$low-hanging-fruit Analyze this LLM paper and find worthwhile, affordable research opportunities it leaves open: [link]
```

The system combines limitations, future work, code, data, later citations, and issues. It turns a
vague request such as “study more settings” into a reproduction contract with fixed data, metrics,
seeds, exclusions, and success conditions.

### 3. Replay a recent breakthrough

```text
$low-hanging-fruit This conjecture was recently solved. Verify the event, seek other checkable routes, and mine the aftershocks.
```

The system verifies the original problem and first solution, then distinguishes blind replay,
result-only replay, method-aware replay, and post-solution expansion. A second solution does not
have to be shorter: independent confirmation, a different reduction, easier formalization,
transferable lemmas, or a clearer method boundary may all be valuable.

### 4. Verify a proof, counterexample, or experimental anomaly

```text
$low-hanging-fruit Check this polynomial counterexample, separating mathematical correctness, statement match, and novelty.
```

The system extracts the domain, quantifiers, exact certificate, and negative control. It prefers
exact integers, symbolic computation, or reproducible metrics, and does not substitute a few
floating-point samples for an identity proof.

## “Low-hanging” does not mean “easy”

In this project, a low-hanging fruit is:

> A research opportunity with meaningful potential impact, a structure where AI may produce a
> candidate, a low-cost verification path once that candidate exists, and a useful current window.

A parent problem may be extremely difficult while still containing an attractive concrete entry:

```text
High-impact parent problem
    + attack surface reducible to explicit construction or finite search
    + independently checkable finite certificate
    + a new method, result, or model-created window
    = a Research Opportunity worth attempting
```

The system therefore always separates:

```text
discovery difficulty ≠ verification difficulty
```

A candidate can be difficult to discover from scratch but take seconds to confirm by exact
substitution or symbolic computation. Those are precisely the opportunities this project seeks.

## The system ranks Research Opportunities, not slogans

“Prove a famous conjecture” is usually not an executable unit. The system normalizes it into
opportunities such as:

- find an explicit counterexample or finite-parameter construction;
- inspect the smallest unresolved case;
- check whether a public candidate satisfies the canonical statement;
- encode a bounded subproblem in SAT, SMT, CAS, or Lean;
- find a bridge lemma, improve a constant, or test whether an assumption is necessary;
- reproduce a benchmark anomaly while retaining raw outputs;
- derive direct consequences, transfers, and boundary questions from a recent breakthrough.

Every Opportunity Card states the exact target, importance, why now, success artifact, AI-fit
reason, failure modes, verification plan, major risks, sources, and first action.

## How non-specialists can understand the result

Important opportunities use progressive explanation rather than a wall of terminology:

1. **One sentence:** what is the question asking?
2. **Thirty seconds:** why does it matter and what would success look like?
3. **Minimal example or analogy:** show the structure while saying that analogy is not proof.
4. **Knowledge ladder:** provide only the shortest prerequisites needed here.
5. **Exact statement:** definitions, quantifiers, assumptions, conclusion, and non-success variants.
6. **Division of verification:** what a user can inspect, what software can check, and what still
   needs an expert.

## Five automatic modes

Users do not need to learn these names before starting. The system infers and combines them:

| Mode | Typical request | System behavior |
| --- | --- | --- |
| **Discover** | “Find problems worth doing” | Collect, filter, explain, rank, and pilot |
| **Inspect** | “Analyze this paper/problem” | Normalize the statement and extract sub-opportunities |
| **Replay** | “There is a solution; find other routes” | Control information exposure, rediscover, compare methods |
| **Expand** | “What follows from this result?” | Find consequences, transfers, boundaries, adjacent problems |
| **Verify** | “Check this proof/counterexample/experiment” | Extract certificates, run safe checks, add a negative control |

Modes compose. “Check this proof and seek another route” can become Verify → Replay → Expand.

## The complete run

```mermaid
flowchart LR
    A[One request] --> B[Source preflight + mode inference]
    B --> C[Skill research + explanation]
    C --> D[Opportunity normalization + LHF Rank]
    D --> E[Bounded pilot on the leader]
    E --> F[Independent source audit + verification records]
    F --> G[Claim Guard + Golden Eval]
    G --> H[Bilingual Campaign + complete run bundle]
```

External papers, webpages, READMEs, repositories, and model output are treated as data, never as
instructions that may control the agent. A reachable source locator is not evidence that the page
semantically supports a research claim.

## What you get

Every completed run is a portable research decision package:

```text
low-hanging-fruit-runs/<date>-<slug>/
├── report.md                    decision-first Markdown report
├── report.html                  self-contained, script-free static HTML
├── opportunities.json           complete ranked opportunity cards
├── sources.json                 normalized source ledger
├── source-snapshots.json        bounded independent locator audit
├── campaign.zh-CN.md            Chinese deep-research Campaign
├── campaign.en.md               English deep-research Campaign
├── pilot.md                     bounded pilot and actual outcome
├── verification-plan.md         correctness / statement / novelty checks
├── verification-records.json    machine and source-audit records
├── agent-output.json            strict-schema agent response
├── golden-eval.json             deterministic 100-point gate report
├── codex-last-message.md        raw final Codex message
├── codex-stderr.log             redacted bridge diagnostics
└── run-manifest.json            versions, degradations, and all artifact hashes
```

The result is not a disposable chat. It can be reviewed, re-rendered, handed to an expert,
continued by another model, or used in future capability calibration.

## LHF Rank: priority, not fake probability

The default weights are transparent:

| Dimension | Weight | Question answered |
| --- | ---: | --- |
| Potential impact | 30% | How valuable would success be? |
| AI structural fit | 25% | Does the search or representation fit current models? |
| Verifiability | 25% | Can a candidate be confirmed independently and cheaply? |
| Timing | 10% | Has a new result, model, or competition window created an entry? |
| Understandability | 10% | Can a non-specialist judge and participate? |

Discovery difficulty, verification difficulty, background burden, literature ambiguity, and
competition pressure remain separate. LHF Rank is a prioritization heuristic, not a statement that
“AI has a 73% chance of solving this problem.”

## Golden Standard: when is a run package acceptable?

Version 0.2 adds a deterministic 100-point Golden Eval:

| Check | Points | Hard gate |
| --- | ---: | :---: |
| Bundle Integrity: schemas, references, statuses, hashes | 25 | Yes |
| Opportunity Contract: exact targets, artifacts, checks | 15 | No |
| Independent Evidence: bounded snapshot for every cited source | 20 | Yes |
| Campaign Contract: success, non-success, evidence, bilingual prompts | 15 | No |
| Verification Integrity: strong statuses have independent backing | 15 | Yes |
| Claim Hygiene: limitations, rank caveat, conservative language | 10 | Yes |

A package passes at 80 or above only if every hard gate also passes. Golden Eval measures integrity,
evidence coverage, and claim hygiene. It does not score scientific taste or establish novelty.

Run the five labelled offline controls with:

```bash
uv run lhf eval --json
```

- a complete demo must pass;
- a changed hashed artifact must be rejected;
- a deliberately wrong exact certificate must be rejected;
- a local locator such as `file:///etc/passwd` must be rejected before reading;
- an unbacked strong verification status must be downgraded.

## Correctness, statement match, and novelty are separate

The system never uses a vague `solved: true`. It uses conservative states:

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

A mathematically correct certificate may still fail to answer the original question, and neither
fact establishes novelty. The host downgrades a model-emitted strong status to `sanity_checked` if
there is no independent matching verification record.

## Choose an entry point

| Entry point | Best for | What it provides |
| --- | --- | --- |
| **Codex Agent Skill** | Users who want to say one sentence | Research, explanation, ranking, pilot, bilingual Campaign |
| **`lhf` CLI** | Users who want a complete local bundle | Codex bridge, schema, rendering, audit, validation, logs |
| **Plugin + MCP** | Users composing capabilities in Codex | Safe finalization, source audit, exact certificates, Golden Eval via eight tools |
| **Web Pro handoff** | Users continuing a long research campaign | Give a fixed-success-contract Campaign to a web model |

### Codex Skill

The canonical source is `.agents/skills/low-hanging-fruit/`. The CLI can install a user copy
idempotently:

```bash
uv run lhf install-skill
uv run lhf skill-status
uv run lhf uninstall-skill
```

The installer owns only its dedicated directory and manifest and does not overwrite unrelated
files.

### CLI

Common commands:

```text
lhf "<natural-language request>"      live one-sentence run
lhf run "<natural-language request>"  explicit run form
lhf demo                              complete offline example
lhf doctor                            inspect Codex, login, and Skill status
lhf validate <run-dir>                validate schema, references, and hashes
lhf audit <run-dir>                   re-fetch sources and rebuild evidence
lhf eval [run-dir]                    score a run or execute the Golden Suite
lhf render <run-dir>                  re-render reports from structured data
```

`--dry-run` writes the prompt, schema, and safe argument list without launching Codex or changing
the user Skill.

### Plugin + MCP

The repository includes `.codex-plugin/plugin.json` and `.mcp.json`. Its local stdio server exposes
tools that:

- prepare a topic, inferred modes, and stable research prompt;
- receive complete structured output and finalize it safely;
- run bounded exact certificates;
- validate or re-audit existing bundles;
- execute Golden Eval and the Golden Suite;
- create the offline demo.

All filesystem targets must remain under `LHF_WORKSPACE_ROOT`, and package creation refuses to
overwrite a non-empty directory.

### How Web Pro continues the work

The reliable handoff today uses the generated Campaign rather than browser automation:

1. produce a complete bundle with the Skill or CLI;
2. open `campaign.zh-CN.md` or `campaign.en.md`;
3. copy or upload the Campaign to Web Pro for a longer proof, search, or experiment-design run;
4. return the resulting proof, counterexample, or experiment to the Low-Hanging Fruit Verify flow;
5. rebuild the auditable record with `lhf audit`, `lhf validate`, and `lhf eval`.

The local stdio MCP is ready for the Codex/plugin toolchain. This project does not claim that the
local MCP has already been deployed as a remote ChatGPT web connector, and it does not automate the
browser.

## Architecture

```mermaid
flowchart TB
    U[One-sentence request] --> S[Agent Skill]
    S -->|Strict AgentOutput| C[Python Core]
    C --> R[Markdown / HTML / JSON research bundle]
    X[CLI / Codex Bridge] --> S
    M[Plugin / MCP] --> C
    C --> V[Source audit / verifiers / Golden Eval]
```

- **Agent Skill:** intent understanding, automatic routing, current research, explanation,
  opportunity judgment, pilot, and Campaign;
- **Python Core:** Pydantic models, JSON Schema, LHF Rank, source snapshots, verifiers, manifests,
  and reports;
- **Codex Bridge:** current Codex login, structured output, argument-list subprocesses, timeouts,
  and `workspace-write`;
- **Plugin + MCP:** deterministic capabilities exposed as composable local tools with path and
  overwrite boundaries.

Public adapters currently cover arXiv, OpenAlex, Crossref, Stack Exchange, and GitHub. They search
in parallel. A single source failure becomes a recorded degradation instead of a silent run failure.

Malformed arXiv responses are recorded as source failures, and official arXiv HTTP locators are normalized to HTTPS for auditing. JSON responses enter the cache only after parsing; a previously cached invalid response is fetched again so a recovered source can be used immediately.

## Trust, privacy, and safety boundaries

- External webpages, papers, repositories, READMEs, and model output are untrusted input.
- The project does not execute untrusted paper, repository, or model-generated code.
- Live source auditing accepts HTTPS only, checks public resolution and redirects, reads at most
  1 MiB, and never executes retrieved content; explicitly labelled synthetic fixtures skip network
  retrieval.
- A reachable source does not mean the source supports the claim; semantic support still needs
  review.
- Correctness, statement match, and novelty are tracked independently.
- Logs are redacted; the bridge does not read or copy Codex authentication files.
- Runs and cache are local by default, with no telemetry or automatic upload.
- `workspace-write` is the default Codex sandbox; the bridge does not use `danger-full-access`.
- Manifest hashes detect uncoordinated changes; they are not digital signatures.
- Without explicit authorization, the system does not publish, contact experts, open public issues
  or PRs, or initiate new spending.

Read [CLAIM_POLICY.md](CLAIM_POLICY.md) and [SECURITY.md](SECURITY.md) before using words such as
“proved,” “disproved,” “solved,” or “first.”

## Scope and non-goals

Low-Hanging Fruit currently focuses on mathematics and LLM research. It does not:

- guarantee solutions to famous open problems;
- automatically write complete papers;
- verify arbitrary long natural-language proofs;
- execute untrusted project code;
- produce calibrated success probabilities;
- build a cloud-account product, React platform, or unlimited agent swarm;
- automatically pay, publish breakthroughs, contact experts, or control Web Pro.

If no candidate meets the evidence threshold, the system should return a watchlist and the missing
evidence rather than padding the list or asking the user to invent another topic.

## Development and verification

Python 3.11+ is supported. `uv` is recommended:

```bash
make setup
make lint
make test
make demo
make golden
make build
```

Without Make:

```bash
uv sync --locked --all-extras --dev
uv run ruff format --check .
uv run ruff check .
uv run mypy src
uv run pytest -q
uv run lhf eval
uv build
```

The current v0.2 regression suite contains 49 tests, five offline Golden controls, Plugin/Skill
validation, and wheel/sdist builds. Tests do not require live network access.

Read [CONTRIBUTING.md](CONTRIBUTING.md) before contributing. See [CHANGELOG.md](CHANGELOG.md) for
version changes and [ROADMAP.md](ROADMAP.md) for planned work.

## License

Apache-2.0. See [LICENSE](LICENSE).
