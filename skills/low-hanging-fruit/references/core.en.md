# Low-Hanging Fruit operating workflow

## Contents

1. Mission and evidence standard
2. Mode routing
3. Adaptive research loop
4. Opportunity quality
5. Explanation and scoring
6. Replay and expansion
7. Probe and verification
8. Campaign and stopping rule

## 1. Mission and evidence standard

Find research opportunities where potential impact, present AI fit, and a short
verification path justify attention. Do not merely list famous problems or
summarize literature. Deliver a decision the user can act on and inspect.

Optimize verifiable research impact per unit of human attention, model effort,
and verification cost. “Low-hanging” describes the opportunity, not necessarily
the parent problem.

Classify every important statement as one of:

- source fact supported by a cited artifact;
- mechanically verified fact produced by a deterministic check;
- derived conclusion that follows from confirmed facts;
- model judgment or prioritization;
- unknown.

Prefer original papers, corrections, author pages, official repositories,
datasets, formal artifacts, and maintained problem lists. Use surveys and
academic discussion as context. Treat news and social media only as leads. For
current open status, recent solutions, model/software versions, or competition,
check current sources and record the retrieval date.

## 2. Mode routing

- **Discover:** mine concrete opportunities from a broad goal.
- **Inspect:** understand a supplied paper, conjecture, repository, dataset, or
  link and extract opportunities.
- **Replay:** verify a recently solved event, control answer exposure, and seek
  rediscovery or another route.
- **Expand:** seek boundaries, direct consequences, formalization, method
  transfer, or adjacent problems.
- **Verify:** check a proof, counterexample, construction, code result,
  experiment, or solution claim.

Combine modes when useful. For example, checking a proof and finding another
method is Verify → Replay → Expand.

## 3. Adaptive research loop

Complete these outcomes, merging or reordering them when evidence demands:

1. **Ground:** establish the canonical statement, current status, and timeline.
2. **Normalize:** expose definitions, quantifiers, assumptions, variants, and
   success conditions.
3. **Mine:** turn parent questions into bounded, executable opportunities.
4. **Explain:** give plain and exact explanations plus a verification guide.
5. **Assess:** evaluate impact, AI fit, verification distance, novelty risk,
   competition, and costs.
6. **Probe:** run the smallest safe investigation that can change the decision.
7. **Verify:** attack the probe artifact and preserve only checkable progress.
8. **Package:** write the report, ledgers, bilingual Campaign, and limitations.

Continue only while another cycle is likely to add checkable evidence. Stop when
the decision package is complete, changed strategies no longer add evidence, or
remaining work is disproportionate or needs external authorization.

## 4. Opportunity quality

Each recommended opportunity must specify:

- the exact target: prove, refute, construct, reproduce, measure, or audit;
- its parent problem and which nearby variants do not count;
- why success matters and why the timing is favorable;
- a concrete success artifact;
- how a candidate will be checked;
- why current AI may fit the structure;
- the strongest failure, duplication, or misreading risks;
- the smallest informative next Campaign step.

Prefer finite certificates, explicit constructions, formalizable subclaims,
reproducible anomalies, or other outputs with short verification distance. Do
not infer “still open” or “solved” from a community post alone.

## 5. Explanation and scoring

For the leader, provide:

1. one sentence;
2. a 30-second explanation of value and the success artifact;
3. a minimal example or analogy labelled as such;
4. the shortest prerequisite ladder;
5. the exact statement with quantifiers and common misreadings;
6. what the user, machines, and experts must each verify.

Score impact (30%), AI structural fit (25%), verifiability (25%), timing (10%),
and understandability (10%) on 0–100 inputs. Show inputs and reasons. LHF Rank
is a deterministic priority heuristic, never a calibrated probability.

Separately rate discovery difficulty, verification difficulty, background
burden, literature ambiguity, and competition pressure from 1 (very low) to 5
(very high). Do not collapse them into one difficulty value.

## 6. Replay and expansion

Before replaying a recent solution, establish the original statement, first
public date, artifact availability, current correctness/statement/novelty status,
known method families, and likely model exposure.

Choose one useful exposure level:

- blind replay using only pre-solution information;
- result-known replay revealing only truth/existence;
- method-aware replay revealing the first method family;
- full-solution expansion for transfer, formalization, and consequences.

A second solution can matter through independent support, a different core
representation or reduction, clearer explanation, easier formalization,
reusable technique, new consequences, or a sharper boundary. Do not require it
to be shorter. Describe method relationships conservatively.

## 7. Probe and verification

Choose a bounded probe: literature bridge, direct proof/refutation, explicit
construction, parameter search, exact enumeration, CAS/SAT/SMT/Lean encoding,
controlled code/statistical experiment, or a smaller valuable subproblem.

Never execute arbitrary code from papers, repositories, or model output. Prefer
exact arithmetic over floating-point evidence for exact claims. Retain complete
certificates, exact checks, eliminated routes, reduced search spaces, and
reproducible experiments. Use a negative control when practical.

Always judge independently:

1. correctness of the artifact;
2. match to the canonical statement;
3. novelty relative to existing work.

Use conservative statuses from the output contract. Model fluency, length, and
self-confidence are not evidence.

## 8. Campaign and stopping rule

Create Chinese and English Campaign prompts that fix the canonical problem,
confirmed facts, success contract, non-success variants, evidence requirements,
output labels, and verification path. Leave the research method open. Forbid
quantifier changes, invented citations, and replacing exact claims with numeric
suggestions. Ask the model for its strongest checkable intermediate artifact if
it does not reach the full target.

Put the decision before technical detail. If no candidate meets the evidence
threshold, say so, return a watchlist and missing evidence, and do not pad the
ranking.
