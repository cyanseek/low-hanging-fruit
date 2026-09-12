"""Build a bounded task for the Codex-hosted Skill."""

from __future__ import annotations

import re

from low_hanging_fruit.models import SourceRecord, WorkMode


def infer_language(request: str) -> str:
    chinese = len(re.findall(r"[\u3400-\u9fff]", request))
    letters = len(re.findall(r"[A-Za-z]", request))
    return "zh-CN" if chinese >= max(1, letters // 4) else "en"


def infer_modes(request: str) -> list[WorkMode]:
    lowered = request.lower()
    modes: list[WorkMode] = []
    keywords = {
        WorkMode.INSPECT: ("paper", "repo", "dataset", "inspect", "论文", "仓库", "数据集", "分析"),
        WorkMode.REPLAY: ("replay", "rediscover", "second solution", "重放", "第二种", "另一种解"),
        WorkMode.EXPAND: ("expand", "follow-on", "consequence", "扩展", "后续", "推论", "迁移"),
        WorkMode.VERIFY: (
            "verify",
            "check proof",
            "counterexample",
            "验证",
            "核查",
            "证明",
            "反例",
        ),
    }
    for mode, words in keywords.items():
        if any(word in lowered for word in words):
            modes.append(mode)
    if not modes or any(
        word in lowered for word in ("find", "discover", "opportunity", "寻找", "发现", "机会")
    ):
        modes.insert(0, WorkMode.DISCOVER)
    return list(dict.fromkeys(modes))


def build_prompt(
    request: str,
    run_dir: str,
    language: str,
    modes: list[WorkMode],
    candidate_sources: list[SourceRecord] | None = None,
    source_degradations: list[str] | None = None,
) -> str:
    mode_text = ", ".join(mode.value for mode in modes)
    grounding = _grounding_context(candidate_sources or [], source_degradations or [])
    return f"""Use the $low-hanging-fruit Skill for this complete task.

User request:
{request}

Host decisions:
- Primary language: {language}
- Initial inferred modes: {mode_text}; revise only if evidence requires it.
- Host run directory: {run_dir}
- Return only one JSON object conforming exactly to the supplied output Schema.
- Produce 3–7 opportunities when quality permits and directly investigate the leader.
- Use current primary/official sources for current-status claims and include retrieval timestamps.
- Keep correctness, statement match, and novelty separate.
- LHF Rank is not a probability; recompute it from the documented five inputs.
- Do not launch lhf or Codex recursively. Do not publish or contact anyone.
- Do not execute untrusted or model-generated code.

Independent host source preflight:
{grounding}

The Python host will validate, deterministically rescore, render, hash, and write the final bundle.
"""


def _grounding_context(sources: list[SourceRecord], degradations: list[str]) -> str:
    if not sources:
        detail = "- No host candidates were available; discover current primary sources yourself."
    else:
        lines = [
            "- These are search candidates, not verified claim support. Inspect before using them."
        ]
        for source in sources[:10]:
            lines.append(
                f"- [{source.id}] {source.title} | {source.source_type} | "
                f"{source.url} | identifier={source.identifier or 'unknown'} | "
                f"retrieved={source.retrieved_at.isoformat()}"
            )
        detail = "\n".join(lines)
    if degradations:
        detail += "\n- Adapter degradations: " + "; ".join(degradations)
    return detail
