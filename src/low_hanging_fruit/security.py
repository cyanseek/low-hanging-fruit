"""Redaction helpers for logs and command metadata."""

from __future__ import annotations

import re

_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|token|authorization|bearer)(\s*[:=]\s*)(\S+)"),
    re.compile(r"(?i)(https?://[^\s:@/]+:)([^@\s]+)(@)"),
)


def redact(text: str) -> str:
    redacted = text
    for pattern in _SECRET_PATTERNS:
        if pattern.groups == 3:
            redacted = pattern.sub(r"\1[REDACTED]\3", redacted)
        else:
            redacted = pattern.sub(r"\1\2[REDACTED]", redacted)
    return redacted
