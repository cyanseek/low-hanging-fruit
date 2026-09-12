"""Conservative host-side claim status gates."""

from __future__ import annotations

from low_hanging_fruit.models import AgentOutput, VerificationRecord, VerificationStatus

STRONG_STATUSES = {
    VerificationStatus.MECHANICALLY_VERIFIED,
    VerificationStatus.INDEPENDENTLY_REPRODUCED,
    VerificationStatus.STATEMENT_MATCHED,
    VerificationStatus.REJECTED,
}


def normalize_unbacked_claims(
    output: AgentOutput, records: list[VerificationRecord] | None = None
) -> AgentOutput:
    """Downgrade strong model statuses that lack an independent matching record."""

    records = records or []
    supported = {
        (record.opportunity_id, record.status)
        for record in records
        if record.independent_of_generation and record.status in STRONG_STATUSES
    }
    downgraded: list[str] = []
    opportunities = []
    for opportunity in output.opportunities:
        if (
            opportunity.current_status not in STRONG_STATUSES
            or (
                opportunity.id,
                opportunity.current_status,
            )
            in supported
        ):
            opportunities.append(opportunity)
            continue
        downgraded.append(f"{opportunity.id}:{opportunity.current_status.value}")
        opportunities.append(
            opportunity.model_copy(
                update={
                    "current_status": VerificationStatus.SANITY_CHECKED,
                    "uncertainties": [
                        *opportunity.uncertainties,
                        "The Python host downgraded the model-emitted strong status because no "
                        "independent matching verification record was supplied.",
                    ],
                }
            )
        )
    if not downgraded:
        return output
    note = "Host claim guard downgraded unbacked model statuses to sanity_checked: " + ", ".join(
        downgraded
    )
    return output.model_copy(
        update={
            "opportunities": opportunities,
            "pilot": "Model-reported pilot; not independently executed by the Python host. "
            + output.pilot,
            "verification_summary": "Host structural check only; research correctness remains "
            "unverified without an independent record. " + output.verification_summary,
            "limitations": [*output.limitations, note],
        }
    )


def strong_statuses_are_backed(
    output: AgentOutput, records: list[VerificationRecord]
) -> tuple[bool, list[str]]:
    supported = {
        (record.opportunity_id, record.status)
        for record in records
        if record.independent_of_generation and record.status in STRONG_STATUSES
    }
    missing = [
        f"{item.id}:{item.current_status.value}"
        for item in output.opportunities
        if item.current_status in STRONG_STATUSES
        and (item.id, item.current_status) not in supported
    ]
    return not missing, missing
