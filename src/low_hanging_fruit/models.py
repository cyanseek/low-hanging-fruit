"""Stable, strict data contracts for research runs."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    """Base model for versioned contracts."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class WorkMode(StrEnum):
    DISCOVER = "discover"
    INSPECT = "inspect"
    REPLAY = "replay"
    EXPAND = "expand"
    VERIFY = "verify"


class VerificationStatus(StrEnum):
    UNVERIFIED = "unverified"
    SANITY_CHECKED = "sanity_checked"
    MECHANICALLY_VERIFIED = "mechanically_verified"
    INDEPENDENTLY_REPRODUCED = "independently_reproduced"
    STATEMENT_MATCHED = "statement_matched"
    NOVELTY_REVIEW_PENDING = "novelty_review_pending"
    EXPERT_REVIEW_PENDING = "expert_review_pending"
    REJECTED = "rejected"


class Assessment(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    PENDING = "pending"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"


class ExecutionStatus(StrEnum):
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class SourceMetadata(StrictModel):
    key: str = Field(min_length=1)
    value: str


class SourceRecord(StrictModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    url: str = Field(min_length=1)
    source_type: str = Field(min_length=1)
    authors: list[str]
    published_at: AwareDatetime | None
    retrieved_at: AwareDatetime
    primary: bool
    snippet: str
    identifier: str | None
    supports: list[str]
    confidence: float = Field(ge=0.0, le=1.0)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    metadata: list[SourceMetadata]


class ScoreBreakdown(StrictModel):
    impact: float = Field(ge=0.0, le=100.0)
    ai_fit: float = Field(ge=0.0, le=100.0)
    verifiability: float = Field(ge=0.0, le=100.0)
    timing: float = Field(ge=0.0, le=100.0)
    understandability: float = Field(ge=0.0, le=100.0)


class ScoreRationale(StrictModel):
    impact: str = Field(min_length=1)
    ai_fit: str = Field(min_length=1)
    verifiability: str = Field(min_length=1)
    timing: str = Field(min_length=1)
    understandability: str = Field(min_length=1)


class OpportunityCard(StrictModel):
    id: str = Field(min_length=1)
    title_en: str = Field(min_length=1)
    title_zh_cn: str = Field(min_length=1)
    domain: str = Field(min_length=1)
    modes: list[WorkMode] = Field(min_length=1)
    summary_en: str = Field(min_length=1)
    summary_zh_cn: str = Field(min_length=1)
    exact_target: str = Field(min_length=1)
    parent_problem_boundary: str = Field(min_length=1)
    importance: str = Field(min_length=1)
    why_now: str = Field(min_length=1)
    success_artifact: str = Field(min_length=1)
    ai_fit_reason: str = Field(min_length=1)
    ai_failure_modes: list[str] = Field(min_length=1)
    verification_plan: list[str] = Field(min_length=1)
    discovery_difficulty: int = Field(ge=1, le=5)
    verification_difficulty: int = Field(ge=1, le=5)
    background_burden: int = Field(ge=1, le=5)
    literature_ambiguity: int = Field(ge=1, le=5)
    competition_pressure: int = Field(ge=1, le=5)
    impact: int = Field(ge=0, le=100)
    ai_fit: int = Field(ge=0, le=100)
    verifiability: int = Field(ge=0, le=100)
    timing: int = Field(ge=0, le=100)
    understandability: int = Field(ge=0, le=100)
    lhf_rank: float = Field(ge=0.0, le=100.0)
    score_breakdown: ScoreBreakdown
    score_rationale: ScoreRationale
    current_status: VerificationStatus
    uncertainties: list[str]
    source_ids: list[str]
    recommended_next_step: str = Field(min_length=1)


class SolutionEvent(StrictModel):
    original_problem: str = Field(min_length=1)
    first_public_at: AwareDatetime | None
    solution_type: str = Field(min_length=1)
    current_credibility: str = Field(min_length=1)
    known_method_families: list[str]
    source_ids: list[str]


class ReplayCard(StrictModel):
    id: str = Field(min_length=1)
    event: SolutionEvent
    information_exposure: str = Field(min_length=1)
    alternative_routes: list[str]
    method_relationship: str = Field(min_length=1)
    follow_on_opportunities: list[str]
    unconfirmed_information: list[str]


class Campaign(StrictModel):
    canonical_problem: str = Field(min_length=1)
    success_contract: list[str] = Field(min_length=1)
    confirmed_facts: list[str]
    non_success_variants: list[str]
    method_freedom: list[str]
    evidence_requirements: list[str] = Field(min_length=1)
    output_contract: list[str] = Field(min_length=1)
    verification_method: list[str] = Field(min_length=1)
    prompt_zh_cn: str = Field(min_length=1)
    prompt_en: str = Field(min_length=1)


class ReproductionRecord(StrictModel):
    arguments: list[str] = Field(min_length=1)
    environment: dict[str, str] = Field(default_factory=dict)
    status: str = Field(pattern=r"^recorded_not_executed$")
    trusted_fixture: bool = False
    notes: list[str] = Field(default_factory=list)


class VerificationRecord(StrictModel):
    id: str = Field(min_length=1)
    opportunity_id: str = Field(min_length=1)
    correctness: Assessment
    statement_match: Assessment
    novelty: Assessment
    verifier: str = Field(min_length=1)
    input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    output_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    execution_status: ExecutionStatus
    status: VerificationStatus
    conclusion: str = Field(min_length=1)
    checks: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    verified_at: AwareDatetime
    independent_of_generation: bool
    reproduction: ReproductionRecord | None = None


class RunManifest(StrictModel):
    schema_version: str = "1.0.0"
    query: str = Field(min_length=1)
    modes: list[WorkMode] = Field(min_length=1)
    language: str = Field(min_length=2)
    created_at: AwareDatetime
    project_version: str = Field(min_length=1)
    codex_version: str | None = None
    git_commit: str | None = None
    command_arguments: list[str] = Field(default_factory=list)
    skill_version: str = Field(min_length=1)
    artifact_files: dict[str, str] = Field(default_factory=dict)
    source_count: int = Field(ge=0)
    verification_results: dict[str, int] = Field(default_factory=dict)
    errors_and_degradations: list[str] = Field(default_factory=list)
    cost: dict[str, float] | None = None


class AgentOutput(StrictModel):
    schema_version: str = Field(pattern=r"^1\.0\.0$")
    query: str = Field(min_length=1)
    modes: list[WorkMode] = Field(min_length=1)
    language: str = Field(min_length=2)
    best_next_step: str = Field(min_length=1)
    why_now: str = Field(min_length=1)
    success_artifact: str = Field(min_length=1)
    verification_summary: str = Field(min_length=1)
    largest_uncertainty: str = Field(min_length=1)
    opportunities: list[OpportunityCard] = Field(min_length=1, max_length=7)
    sources: list[SourceRecord]
    campaign: Campaign
    pilot: str = Field(min_length=1)
    replay_cards: list[ReplayCard]
    assumptions: list[str]
    limitations: list[str]


def verification_counts(records: list[VerificationRecord]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in records:
        counts[record.status.value] = counts.get(record.status.value, 0) + 1
    return dict(sorted(counts.items()))


def ensure_aware(value: datetime) -> datetime:
    """Type-level documentation helper retained for callers creating fixtures."""

    if value.tzinfo is None:
        raise ValueError("timestamps must include a timezone")
    return value
