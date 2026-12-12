from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"\b(?:\+?\d[\d\s().-]{7,}\d)\b")
CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
NRIC_RE = re.compile(r"\b\d{6}[- ]?\d{2}[- ]?\d{4}\b")  # MY NRIC-like
ACCOUNT_RE = re.compile(r"\b(?:acct|account|iban|wallet)[\s:#-]*([A-Z0-9-]{6,})\b", re.IGNORECASE)


@dataclass
class PIIFinding:
    entity_type: str
    start: int
    end: int
    score: float
    text: str


@dataclass
class PIIScrubResult:
    redacted_text: str
    findings: list[dict[str, Any]] = field(default_factory=list)
    engine: str = "regex"


class PIIScrubber:
    """PII detection/redaction with Presidio when available, regex fallback otherwise.

    Designed for AML evidence/LLM prompts: safe default is to redact before any
    external LLM gateway call.
    """

    def __init__(self, enabled: bool = True, use_presidio: bool = True):
        self.enabled = enabled
        self.use_presidio = use_presidio
        self._analyzer = None
        self._anonymizer = None

    def _load_presidio(self):
        if self._analyzer is not None and self._anonymizer is not None:
            return True
        if not self.use_presidio:
            return False
        try:
            from presidio_analyzer import AnalyzerEngine  # type: ignore
            from presidio_anonymizer import AnonymizerEngine  # type: ignore

            self._analyzer = AnalyzerEngine()
            self._anonymizer = AnonymizerEngine()
            return True
        except Exception:
            return False

    def analyze(self, text: str) -> list[PIIFinding]:
        if not text:
            return []
        if self._load_presidio():
            results = self._analyzer.analyze(text=text, language="en")
            out: list[PIIFinding] = []
            for r in results:
                out.append(
                    PIIFinding(
                        entity_type=str(r.entity_type),
                        start=int(r.start),
                        end=int(r.end),
                        score=float(getattr(r, "score", 0.0)),
                        text=text[r.start : r.end],
                    )
                )
            return out
        return self._regex_analyze(text)

    def _regex_analyze(self, text: str) -> list[PIIFinding]:
        findings: list[PIIFinding] = []
        patterns = [
            ("EMAIL_ADDRESS", EMAIL_RE, 0.99),
            ("PHONE_NUMBER", PHONE_RE, 0.85),
            ("CREDIT_CARD", CARD_RE, 0.80),
            ("MY_NRIC", NRIC_RE, 0.90),
            ("ACCOUNT_ID", ACCOUNT_RE, 0.70),
        ]
        for label, rx, score in patterns:
            for m in rx.finditer(text):
                findings.append(
                    PIIFinding(
                        entity_type=label,
                        start=m.start(),
                        end=m.end(),
                        score=score,
                        text=m.group(0),
                    )
                )
        # de-overlap (prefer higher score/longer)
        findings.sort(key=lambda f: (f.start, -(f.end - f.start), -f.score))
        merged: list[PIIFinding] = []
        last_end = -1
        for f in findings:
            if f.start < last_end:
                continue
            merged.append(f)
            last_end = f.end
        return merged

    def redact(self, text: str, placeholder_template: str = "<{entity_type}>") -> PIIScrubResult:
        if not self.enabled or not text:
            return PIIScrubResult(redacted_text=text, findings=[], engine="disabled" if not self.enabled else "none")

        if self._load_presidio():
            results = self._analyzer.analyze(text=text, language="en")
            if not results:
                return PIIScrubResult(redacted_text=text, findings=[], engine="presidio")
            # manual replacement to keep deterministic placeholders
            items = sorted(results, key=lambda r: r.start, reverse=True)
            redacted = text
            findings: list[dict[str, Any]] = []
            for r in items:
                token = placeholder_template.format(entity_type=r.entity_type)
                redacted = redacted[: r.start] + token + redacted[r.end :]
                findings.append(
                    {
                        "entity_type": r.entity_type,
                        "start": int(r.start),
                        "end": int(r.end),
                        "score": float(getattr(r, "score", 0.0)),
                    }
                )
            findings.reverse()
            return PIIScrubResult(redacted_text=redacted, findings=findings, engine="presidio")

        findings_obj = self._regex_analyze(text)
        redacted = text
        for f in sorted(findings_obj, key=lambda x: x.start, reverse=True):
            token = placeholder_template.format(entity_type=f.entity_type)
            redacted = redacted[: f.start] + token + redacted[f.end :]
        return PIIScrubResult(
            redacted_text=redacted,
            findings=[{"entity_type": f.entity_type, "start": f.start, "end": f.end, "score": f.score} for f in findings_obj],
            engine="regex",
        )
