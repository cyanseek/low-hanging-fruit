"""Deterministic offline demonstration bundle."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from low_hanging_fruit.assessment.scoring import rescore_opportunity
from low_hanging_fruit.evaluation import GoldenEvaluator
from low_hanging_fruit.models import (
    AgentOutput,
    Assessment,
    Campaign,
    ExecutionStatus,
    OpportunityCard,
    ReplayCard,
    ReproductionRecord,
    RunManifest,
    ScoreBreakdown,
    ScoreRationale,
    SolutionEvent,
    SourceMetadata,
    SourceRecord,
    VerificationRecord,
    VerificationStatus,
    WorkMode,
)
from low_hanging_fruit.reporting import render_bundle
from low_hanging_fruit.runs import (
    finalize_manifest,
    initial_manifest,
    sha256_bytes,
    stable_json_bytes,
    write_json,
)
from low_hanging_fruit.sources.base import content_hash
from low_hanging_fruit.verification.evidence import SourceAuditor, evidence_records
from low_hanging_fruit.verification.exact_math import ExactMathVerifier

DEMO_QUERY = "Synthetic offline tour of mathematics, replay, and LLM opportunities"


def build_demo(run_dir: Path, workspace: Path) -> RunManifest:
    run_dir.mkdir(parents=True, exist_ok=True)
    retrieved = datetime(2026, 8, 17, 0, 0, tzinfo=UTC)
    sources = [
        _source(
            "demo-math",
            "Synthetic exact-arithmetic fixture",
            "synthetic://demo/exact-math",
            "Supports only the finite sum-of-odd-integers demo certificate.",
            retrieved,
        ),
        _source(
            "demo-replay",
            "Synthetic replay fixture",
            "synthetic://demo/replay",
            "A fabricated solved event used only to demonstrate controlled replay fields.",
            retrieved,
        ),
        _source(
            "demo-llm",
            "Synthetic LLM benchmark fixture",
            "synthetic://demo/llm",
            "A fabricated label-swap anomaly used only to demonstrate a reproducible research package.",
            retrieved,
        ),
    ]
    opportunities = [
        _opportunity(
            id="exact-odd-sum",
            title_en="Audit a finite exact-arithmetic certificate",
            title_zh="审计一个有限精确算术证书",
            domain="mathematics / exact arithmetic",
            modes=[WorkMode.VERIFY],
            summary_en="Check that the first n odd integers sum exactly to n squared.",
            summary_zh="检查前 n 个奇数之和是否精确等于 n 的平方。",
            exact_target="For n=10, verify with exact integers that sum(2k+1, k=0..9)=100=10^2.",
            source_id="demo-math",
            scores=(35, 90, 100, 70, 95),
            difficulties=(1, 1, 1, 1, 1),
            status=VerificationStatus.MECHANICALLY_VERIFIED,
            next_step="Inspect the positive and deliberately corrupted certificates side by side.",
        ),
        _opportunity(
            id="synthetic-replay",
            title_en="Replay a synthetic finite-graph counterexample",
            title_zh="重放一个合成有限图反例",
            domain="mathematics / graph search",
            modes=[WorkMode.REPLAY, WorkMode.EXPAND],
            summary_en="Compare blind and method-aware rediscovery on a labelled synthetic event.",
            summary_zh="在明确标注的合成事件上比较盲重放与方法已知重放。",
            exact_target="Produce a graph certificate satisfying the fixture predicate without using its stored witness.",
            source_id="demo-replay",
            scores=(50, 78, 88, 60, 76),
            difficulties=(3, 2, 2, 1, 1),
            status=VerificationStatus.SANITY_CHECKED,
            next_step="Run a blind finite search and compare the representation to the fixture method family.",
        ),
        _opportunity(
            id="synthetic-llm-anomaly",
            title_en="Reproduce a synthetic label-swap anomaly",
            title_zh="复现一个合成标签交换异常",
            domain="LLM research / evaluation",
            modes=[WorkMode.DISCOVER, WorkMode.VERIFY],
            summary_en="Test whether a documented metric changes under a deterministic label permutation.",
            summary_zh="测试一个明确指标是否在确定性标签置换后发生变化。",
            exact_target="Recompute the fixture metric under identity and swapped labels with fixed seed and exclusions.",
            source_id="demo-llm",
            scores=(55, 82, 92, 68, 82),
            difficulties=(2, 2, 2, 1, 2),
            status=VerificationStatus.UNVERIFIED,
            next_step="Run the two fixed-label conditions and retain raw predictions and metric inputs.",
        ),
        _opportunity(
            id="damaged-odd-sum",
            title_en="Negative control: a corrupted integer certificate",
            title_zh="负面对照：损坏的整数证书",
            domain="mathematics / verifier control",
            modes=[WorkMode.VERIFY],
            summary_en="Deliberately claim that the first eight odd integers sum to 63.",
            summary_zh="故意声称前八个奇数之和为 63。",
            exact_target="Submit n=8 and claimed_total=63 to the same exact verifier.",
            source_id="demo-math",
            scores=(10, 95, 100, 30, 100),
            difficulties=(1, 1, 1, 1, 1),
            status=VerificationStatus.REJECTED,
            next_step="Confirm rejection and use it to audit that the verifier is not accepting every input.",
        ),
    ]
    campaign = Campaign(
        canonical_problem="Audit the finite sum-of-odd-integers certificate using exact arithmetic.",
        success_contract=[
            "Return the exact integer sum",
            "Compare it to n^2 and the claimed total",
        ],
        confirmed_facts=["This entire run is a synthetic offline demonstration."],
        non_success_variants=["Floating-point sampling", "A prose-only assertion"],
        method_freedom=[
            "Direct exact summation",
            "Symbolic simplification",
            "Independent enumeration",
        ],
        evidence_requirements=["Exact integer inputs", "Auditable check list", "Negative control"],
        output_contract=[
            "Separate accepted and rejected certificates",
            "Do not make novelty claims",
        ],
        verification_method=[
            "Compute every term as an exact integer.",
            "Compare the sum with n squared and the submitted claim.",
            "Change one claimed value and require rejection.",
        ],
        prompt_zh_cn=(
            "使用精确整数验证前 n 个奇数之和等于 n²。分别检查 n=10、声明值 100 的正例，"
            "以及 n=8、声明值 63 的负面对照。输出逐项检查；不要把本合成 Demo 描述为新研究。"
        ),
        prompt_en=(
            "Using exact integers, verify that the first n odd numbers sum to n². Check the positive "
            "case n=10 with claim 100 and the negative control n=8 with claim 63. Emit auditable "
            "checks and do not describe this synthetic demo as new research."
        ),
    )
    replay = ReplayCard(
        id="replay-synthetic-graph-event",
        event=SolutionEvent(
            original_problem="Synthetic fixture: find a finite graph satisfying predicate P.",
            first_public_at=retrieved,
            solution_type="synthetic finite certificate",
            current_credibility="Fixture-only; not a real research event.",
            known_method_families=["bounded enumeration"],
            source_ids=["demo-replay"],
        ),
        information_exposure="blind replay",
        alternative_routes=["SAT encoding", "symmetry-reduced enumeration"],
        method_relationship="Not executed; routes are recorded only as demo alternatives.",
        follow_on_opportunities=["Compare certificate size after symmetry reduction."],
        unconfirmed_information=["No real-world novelty or priority applies to this fixture."],
    )
    output = AgentOutput(
        schema_version="1.0.0",
        query=DEMO_QUERY,
        modes=[WorkMode.DISCOVER, WorkMode.REPLAY, WorkMode.VERIFY],
        language="en",
        best_next_step="Inspect the exact positive and negative certificates to see the full trust boundary.",
        why_now="The offline fixture makes every artifact and verification decision inspectable without network or Codex.",
        success_artifact="A complete report bundle with one accepted and one rejected exact certificate.",
        verification_summary="The exact verifier uses SymPy integers, checks n², and never executes submitted code.",
        largest_uncertainty="Synthetic opportunities demonstrate mechanics, not present-day research novelty.",
        opportunities=opportunities,
        sources=sources,
        campaign=campaign,
        pilot="The positive n=10 certificate passed. The changed n=8 claim of 63 was rejected; the exact value is 64.",
        replay_cards=[replay],
        assumptions=["All research content is synthetic and intentionally offline."],
        limitations=[
            "The demo cannot support claims about current literature or model capability."
        ],
    )
    verifier = ExactMathVerifier()
    records = [
        verifier.verify(
            {"certificate_type": "sum_first_odds", "n": 10, "claimed_total": 100},
            "exact-odd-sum",
        ),
        verifier.verify(
            {"certificate_type": "sum_first_odds", "n": 8, "claimed_total": 63},
            "damaged-odd-sum",
        ),
        VerificationRecord(
            id="record-synthetic-llm-reproduction",
            opportunity_id="synthetic-llm-anomaly",
            correctness=Assessment.PENDING,
            statement_match=Assessment.PENDING,
            novelty=Assessment.PENDING,
            verifier="safe-command/record-only-v1",
            input_hash=sha256_bytes(stable_json_bytes({"fixture": "synthetic-llm"})),
            output_hash=sha256_bytes(stable_json_bytes({"executed": False})),
            execution_status=ExecutionStatus.SKIPPED,
            status=VerificationStatus.UNVERIFIED,
            conclusion="A reproduction command and environment were recorded but not executed.",
            limitations=["The synthetic evaluator is illustrative and no result was produced."],
            verified_at=retrieved,
            independent_of_generation=False,
            reproduction=ReproductionRecord(
                arguments=[
                    "python",
                    "-m",
                    "fixture_evaluator",
                    "--seed",
                    "17",
                    "--labels",
                    "identity,swapped",
                ],
                environment={"python": ">=3.11", "dataset": "synthetic-fixture-v1"},
                status="recorded_not_executed",
                trusted_fixture=True,
                notes=["Record only; the host did not execute this command."],
            ),
        ),
    ]
    snapshots = SourceAuditor().audit(sources)
    records.extend(evidence_records(output, snapshots))
    write_json(run_dir / "source-snapshots.json", snapshots)
    render_bundle(output, records, run_dir)
    (run_dir / "codex-last-message.md").write_text(
        "Offline demo: Codex was not invoked.\n", encoding="utf-8"
    )
    (run_dir / "codex-stderr.log").write_text("", encoding="utf-8")
    (run_dir / "codex-events.jsonl").write_text("", encoding="utf-8")
    write_json(
        run_dir / "command-metadata.json",
        {"arguments": [], "sandbox": None, "launched": False, "offline_demo": True},
    )
    manifest = initial_manifest(
        query=DEMO_QUERY,
        modes=output.modes,
        language=output.language,
        workspace=workspace,
        command_arguments=["lhf", "demo"],
    )
    manifest = finalize_manifest(
        run_dir,
        manifest,
        source_count=len(sources),
        verification_records=records,
        degradations=["Offline synthetic demo: no live source or Codex call was attempted."],
    )
    write_json(run_dir / "golden-eval.json", GoldenEvaluator().evaluate(run_dir))
    return finalize_manifest(
        run_dir,
        manifest,
        source_count=len(sources),
        verification_records=records,
        degradations=["Offline synthetic demo: no live source or Codex call was attempted."],
    )


def _source(id_: str, title: str, url: str, snippet: str, retrieved: datetime) -> SourceRecord:
    raw = {"id": id_, "title": title, "url": url, "snippet": snippet}
    return SourceRecord(
        id=id_,
        title=title,
        url=url,
        source_type="synthetic-demo",
        authors=["Low-Hanging Fruit fixture"],
        published_at=None,
        retrieved_at=retrieved,
        primary=False,
        snippet=snippet,
        identifier=id_,
        supports=[],
        confidence=1.0,
        content_hash=content_hash(raw),
        metadata=[SourceMetadata(key="synthetic", value="true")],
    )


def _opportunity(
    *,
    id: str,
    title_en: str,
    title_zh: str,
    domain: str,
    modes: list[WorkMode],
    summary_en: str,
    summary_zh: str,
    exact_target: str,
    source_id: str,
    scores: tuple[int, int, int, int, int],
    difficulties: tuple[int, int, int, int, int],
    status: VerificationStatus,
    next_step: str,
) -> OpportunityCard:
    impact, ai_fit, verifiability, timing, understandability = scores
    discovery, verification, background, ambiguity, competition = difficulties
    card = OpportunityCard(
        id=id,
        title_en=title_en,
        title_zh_cn=title_zh,
        domain=domain,
        modes=modes,
        summary_en=summary_en,
        summary_zh_cn=summary_zh,
        exact_target=exact_target,
        parent_problem_boundary="Synthetic fixture only; it is not an open-problem or novelty claim.",
        importance="Demonstrates an auditable research-opportunity and verification contract.",
        why_now="It is deterministic, offline, and suitable for installation and CI smoke tests.",
        success_artifact="A structured card plus an inspectable verification record.",
        ai_fit_reason="The bounded structure is easy to express and independently check.",
        ai_failure_modes=["Treating the fixture as current research", "Changing the exact target"],
        verification_plan=[
            "Validate the strict schema",
            "Check the named artifact deterministically",
        ],
        discovery_difficulty=discovery,
        verification_difficulty=verification,
        background_burden=background,
        literature_ambiguity=ambiguity,
        competition_pressure=competition,
        impact=impact,
        ai_fit=ai_fit,
        verifiability=verifiability,
        timing=timing,
        understandability=understandability,
        lhf_rank=0,
        score_breakdown=ScoreBreakdown(
            impact=impact,
            ai_fit=ai_fit,
            verifiability=verifiability,
            timing=timing,
            understandability=understandability,
        ),
        score_rationale=ScoreRationale(
            impact="Demo value only.",
            ai_fit="Bounded structured task.",
            verifiability="Deterministic artifact.",
            timing="Useful as an offline smoke test.",
            understandability="Small self-contained fixture.",
        ),
        current_status=status,
        uncertainties=["No real-world novelty inference is permitted."],
        source_ids=[source_id],
        recommended_next_step=next_step,
    )
    return rescore_opportunity(card)
