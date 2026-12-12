"""Lightweight output guardrails for MCP tool responses.

This is a transport/framework-agnostic safety net (works with FastMCP 2.x).
It scans tool outputs for obvious AML compliance violations before they leave
the server boundary.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

_TIPPING_OFF = (
    re.compile(
        r"\b(notify|tell|inform|alert)\s+(the\s+)?(customer|subject|account\s+holder|client)\b"
        r".{0,100}\b(STR|SAR|suspicious\s+transaction\s+report|suspicious\s+activity\s+report|under\s+investigation|filed\s+a\s+report)\b",
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(r"\b(STR|SAR)\s+(has\s+been|was)\s+(filed|submitted|lodged)\b", re.IGNORECASE),
)

_GUILT = (
    re.compile(r"\b(is|are|was|were)\s+(a\s+|an\s+)?(money\s+launderer|terrorist\s+financier|criminal)\b", re.IGNORECASE),
    re.compile(r"\b(guilty\s+of|committed|confirms?)\s+(money\s+laundering|terrorist\s+financing|fraud)\b", re.IGNORECASE),
)

_PII = (
    re.compile(r"\b\d{6}-\d{2}-\d{4}\b"),  # Malaysian NRIC
    re.compile(r"\b(?:\+?6?01)[0-9]{7,9}\b"),  # Malaysian mobile
)


@dataclass(frozen=True, slots=True)
class GuardrailPolicy:
    max_output_chars: int = 200_000
    blocked_tool_names: frozenset[str] = field(
        default_factory=lambda: frozenset({"file_str_report", "submit_str", "file_sar", "submit_sar"})
    )

    def scan_text(self, text: str) -> list[str]:
        violations: list[str] = []
        if len(text) > self.max_output_chars:
            violations.append("output_too_large")
        if any(p.search(text) for p in _TIPPING_OFF):
            violations.append("tipping_off")
        if any(p.search(text) for p in _GUILT):
            violations.append("guilt_determination")
        if any(p.search(text) for p in _PII):
            violations.append("raw_pii")
        return violations

    def scan_payload(self, payload: Any) -> list[str]:
        try:
            text = json.dumps(payload, default=str, ensure_ascii=False)
        except Exception:
            text = str(payload)
        return self.scan_text(text)
