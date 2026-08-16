"""Decision-first report rendering."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from low_hanging_fruit.assessment.labels import difficulty_label
from low_hanging_fruit.models import AgentOutput, VerificationRecord
from low_hanging_fruit.runs import write_json


def render_bundle(
    output: AgentOutput, records: list[VerificationRecord], run_dir: Path
) -> list[Path]:
    run_dir.mkdir(parents=True, exist_ok=True)
    write_json(run_dir / "opportunities.json", output.opportunities)
    write_json(run_dir / "sources.json", output.sources)
    write_json(run_dir / "verification-records.json", records)
    write_json(run_dir / "agent-output.json", output)
    (run_dir / "campaign.zh-CN.md").write_text(
        f"# 研究 Campaign\n\n{output.campaign.prompt_zh_cn.strip()}\n", encoding="utf-8"
    )
    (run_dir / "campaign.en.md").write_text(
        f"# Research Campaign\n\n{output.campaign.prompt_en.strip()}\n", encoding="utf-8"
    )
    (run_dir / "pilot.md").write_text(
        f"# Bounded pilot\n\n{output.pilot.strip()}\n", encoding="utf-8"
    )
    (run_dir / "verification-plan.md").write_text(
        _verification_plan(output, records), encoding="utf-8"
    )
    markdown = render_markdown(output, records)
    (run_dir / "report.md").write_text(markdown, encoding="utf-8")
    (run_dir / "report.html").write_text(render_html(output, records), encoding="utf-8")
    return [path for path in run_dir.iterdir() if path.is_file()]


def render_markdown(output: AgentOutput, records: list[VerificationRecord]) -> str:
    lines = [
        "# Low-Hanging Fruit research report",
        "",
        "> LHF Rank is a prioritization heuristic, not a calibrated success probability.",
        "",
        "## Best next move",
        "",
        output.best_next_step,
        "",
        "## Why now",
        "",
        output.why_now,
        "",
        "## Success artifact",
        "",
        output.success_artifact,
        "",
        "## How to verify",
        "",
        output.verification_summary,
        "",
        "## Largest uncertainty",
        "",
        output.largest_uncertainty,
        "",
        "## Ranked opportunity cards",
        "",
    ]
    for index, opportunity in enumerate(
        sorted(output.opportunities, key=lambda item: item.lhf_rank, reverse=True), start=1
    ):
        lines.extend(
            [
                f"### {index}. {opportunity.title_en} / {opportunity.title_zh_cn}",
                "",
                f"**LHF Rank:** {opportunity.lhf_rank:.2f}/100 · **Status:** `{opportunity.current_status.value}`",
                "",
                opportunity.summary_en,
                "",
                f"- Exact target: {opportunity.exact_target}",
                f"- Parent boundary: {opportunity.parent_problem_boundary}",
                f"- Success artifact: {opportunity.success_artifact}",
                f"- AI fit: {opportunity.ai_fit_reason}",
                f"- Next step: {opportunity.recommended_next_step}",
                "",
            ]
        )
    leader = max(output.opportunities, key=lambda item: item.lhf_rank)
    lines.extend(
        [
            "## Progressive explanation of the leader",
            "",
            f"**One sentence:** {leader.summary_en}",
            "",
            f"**Why it matters:** {leader.importance}",
            "",
            f"**Exact statement:** {leader.exact_target}",
            "",
            f"**Boundary:** {leader.parent_problem_boundary}",
            "",
            "## Score and difficulty split",
            "",
            "| Axis | Value |",
            "|---|---:|",
            f"| Impact | {leader.impact}/100 |",
            f"| AI structural fit | {leader.ai_fit}/100 |",
            f"| Verifiability | {leader.verifiability}/100 |",
            f"| Timing | {leader.timing}/100 |",
            f"| Understandability | {leader.understandability}/100 |",
            f"| Discovery difficulty | {leader.discovery_difficulty}/5 ({difficulty_label(leader.discovery_difficulty)}) |",
            f"| Verification difficulty | {leader.verification_difficulty}/5 ({difficulty_label(leader.verification_difficulty)}) |",
            f"| Background burden | {leader.background_burden}/5 |",
            f"| Literature ambiguity | {leader.literature_ambiguity}/5 |",
            f"| Competition pressure | {leader.competition_pressure}/5 |",
            "",
            "## Pilot result",
            "",
            output.pilot,
            "",
            "## Replay and expansion",
            "",
        ]
    )
    if output.replay_cards:
        for replay in output.replay_cards:
            lines.extend(
                [
                    f"### {replay.id}",
                    "",
                    f"- Original problem: {replay.event.original_problem}",
                    f"- Exposure: {replay.information_exposure}",
                    f"- Method relationship: {replay.method_relationship}",
                    f"- Follow-ons: {'; '.join(replay.follow_on_opportunities) or 'None recorded'}",
                    "",
                ]
            )
    else:
        lines.extend(["No replay event was needed for this run.", ""])
    lines.extend(
        [
            "## 中文 Campaign",
            "",
            output.campaign.prompt_zh_cn,
            "",
            "## English Campaign",
            "",
            output.campaign.prompt_en,
            "",
            "## Sources",
            "",
        ]
    )
    if output.sources:
        for source in output.sources:
            lines.append(f"- [{source.title}]({source.url}) — `{source.id}`")
    else:
        lines.append("- No external sources; this run is explicitly synthetic/offline.")
    lines.extend(["", "## Claim status, assumptions, and limitations", ""])
    for record in records:
        lines.append(f"- `{record.status.value}` — {record.conclusion}")
    lines.extend(f"- Assumption: {item}" for item in output.assumptions)
    lines.extend(f"- Limitation: {item}" for item in output.limitations)
    return "\n".join(lines).rstrip() + "\n"


def render_html(output: AgentOutput, records: list[VerificationRecord]) -> str:
    template_dir = Path(__file__).parent / "templates"
    environment = Environment(
        loader=FileSystemLoader(template_dir),
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = environment.get_template("report.html.j2")
    opportunities = sorted(output.opportunities, key=lambda item: item.lhf_rank, reverse=True)
    return template.render(output=output, opportunities=opportunities, records=records)


def _verification_plan(output: AgentOutput, records: list[VerificationRecord]) -> str:
    lines = [
        "# Verification plan",
        "",
        "Correctness, statement match, and novelty are independent gates.",
        "",
        "## Planned checks",
        "",
    ]
    for step in output.campaign.verification_method:
        lines.append(f"- {step}")
    lines.extend(["", "## Executed records", ""])
    for record in records:
        lines.append(
            f"- `{record.id}`: correctness={record.correctness.value}, "
            f"statement_match={record.statement_match.value}, novelty={record.novelty.value}, "
            f"status={record.status.value}"
        )
    return "\n".join(lines).rstrip() + "\n"
