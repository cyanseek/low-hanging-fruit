"""JSON Schema export and validation helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from pydantic import BaseModel

from low_hanging_fruit.models import (
    AgentOutput,
    GoldenEvalReport,
    GoldenSuiteReport,
    OpportunityCard,
    ReproductionRecord,
    RunManifest,
    SourceRecord,
    SourceSnapshot,
    VerificationRecord,
)

SCHEMA_MODELS: dict[str, type[BaseModel]] = {
    "agent-output.schema.json": AgentOutput,
    "golden-eval.schema.json": GoldenEvalReport,
    "golden-suite.schema.json": GoldenSuiteReport,
    "opportunity-card.schema.json": OpportunityCard,
    "reproduction-record.schema.json": ReproductionRecord,
    "research-run.schema.json": RunManifest,
    "source-record.schema.json": SourceRecord,
    "source-snapshot.schema.json": SourceSnapshot,
    "verification-record.schema.json": VerificationRecord,
}


def export_schemas(target: Path) -> list[Path]:
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for filename, model in SCHEMA_MODELS.items():
        destination = target / filename
        destination.write_text(
            json.dumps(model.model_json_schema(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        written.append(destination)
    return written


def validate_json(data: Any, schema_name: str) -> None:
    model = SCHEMA_MODELS[schema_name]
    schema = model.model_json_schema()
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(data)
