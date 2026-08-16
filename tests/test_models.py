from __future__ import annotations

from datetime import datetime

import pytest
from pydantic import ValidationError

from low_hanging_fruit.models import AgentOutput, SourceRecord


def test_stable_models_forbid_unknown_fields() -> None:
    with pytest.raises(ValidationError, match="Extra inputs"):
        SourceRecord.model_validate(
            {
                "id": "source",
                "title": "Title",
                "url": "https://example.invalid",
                "source_type": "fixture",
                "retrieved_at": "2026-01-01T00:00:00Z",
                "confidence": 1,
                "content_hash": "0" * 64,
                "unexpected": True,
            }
        )


def test_timestamps_must_be_timezone_aware() -> None:
    with pytest.raises(ValidationError):
        SourceRecord(
            id="source",
            title="Title",
            url="https://example.invalid",
            source_type="fixture",
            retrieved_at=datetime(2026, 1, 1),
            confidence=1,
            content_hash="0" * 64,
        )


def test_agent_schema_is_closed() -> None:
    schema = AgentOutput.model_json_schema()
    assert schema["additionalProperties"] is False
    assert schema["properties"]["opportunities"]["maxItems"] == 7
