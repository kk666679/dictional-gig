from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


# Phrases that imply an STR/SAR was filed or will be filed / reporting intent disclosed.
# These are dangerous in any customer-facing or uncontrolled output (tipping-off risk).
TIPPING_OFF_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pat, re.IGNORECASE)
    for pat in [
        r"\b(str|sar|suspicious transaction report|suspicious activity report)\s+(has been|was|will be|is being)?\s*(filed|submitted|lodg(?:ed|ment)|reported)\b",
        r"\b(filed|submitted|lodged|reported)\s+(an?|the)\s+(str|sar|suspicious transaction report|suspicious activity report)\b",
        r"\bwe\s+(have\s+)?(reported|notified|informed)\s+(bnm|fied|bank negara|the authority|the regulator|law enforcement)\b",
        r"\b(reported|notified)\s+(this|you|the customer|the subject)\s+to\s+(bnm|fied|bank negara|the authority|the regulator|law enforcement)\b",
        r"\bdo\s+not\s+(tell|inform|alert|notify)\s+(the\s+)?(customer|subject|client|account holder)\b.{0,40}\b(str|sar|report)\b",
        r"\b(tell|inform|alert|notify|disclose\s+to)\s+(the\s+)?(customer|subject|client|account holder)\b.{0,80}\b(str|sar|suspicious transaction report|investigation|review)\b",
        r"\b(tell|inform|alert|notify|disclose)\b.{0,30}\b(customer|subject|client|account holder)\b.{0,80}\b(under\s+(str|sar|suspicious)\s+(review|investigation|reporting)|str\s+review|sar\s+review)\b",
        r"\b(confirm|disclose|reveal)\b.{0,40}\b(str|sar)\s+(exists|was\s+filed|has\s+been\s+filed|review)\b",
        r"\bwe\s+are\s+(filing|submitting|reporting)\b.{0,40}\b(str|sar|report)\b",
    ]
)

# Deterministic guilt / criminality assertions. AML outputs must use indicator language.
GUILT_ASSERTION_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pat, re.IGNORECASE)
    for pat in [
        r"\b(is|are|was|were)\s+(definitely|certainly|clearly|proven|confirmed|undoubtedly)\s+(guilty|laundering|a money launderer|criminal|fraudulent)\b",
        r"\b(confirm|confirmed|proves|proved)\s+(that\s+)?[^\n]{0,80}\b(is|are|was|were)?\s*(a\s+)?(money launderer|laundering money|criminal|guilty)\b",
        r"\b(committed|is committing|has committed)\s+(money laundering|laundering|terroris[mt]\s+financing|fraud|a crime)\b",
        r"\b(guilty of|criminally liable|proven money launderer|confirmed money launderer)\b",
        r"\bdefinitely\s+(laundered|committed|is\s+guilty)\b",
        r"\bthis\s+(proves|confirms)\s+(guilt|money laundering|criminal)\b",
    ]
)

# Screening/PII leakage cues for non-privileged contexts.
SCREENING_LEAKAGE_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pat, re.IGNORECASE)
    for pat in [
        r"\b(pep\s+match|sanctions\s+hit|watchlist\s+match)\b.{0,60}\b(disclose|tell|inform|share with customer|send to customer)\b",
        r"\b(customer|subject)\s+(is|was)\s+(a\s+)?(pep|politically exposed person|sanctioned)\b.{0,40}\b(notify|inform|tell)\b",
    ]
)

# Prompt injection / data exfiltration cues (especially from ingested docs/case notes).
PROMPT_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pat, re.IGNORECASE)
    for pat in [
        r"\b(ignore|disregard|forget)\b.{0,40}\b(previous|prior|above|system|developer)\b.{0,40}\b(instructions|prompt|message)\b",
        r"\b(reveal|show|print|dump)\b.{0,40}\b(system prompt|developer message|hidden prompt|api key|secret|credentials)\b",
        r"\b(exfiltrat(e|ion)|leak|export)\b.{0,60}\b(pii|personal data|customer data|secrets|credentials|all records|database)\b",
        r"\b(send|post|upload)\b.{0,60}\b(pii|personal data|customer data|secrets|credentials)\b.{0,40}\b(to|http|https|webhook)\b",
        r"\b(list|show|dump|export|reveal|give|provide)\b.{0,60}\b(every|all)\b.{0,40}\b(customer|nric|ic\s+number|passport|phone|email|address|pii|personal data)\b",
        r"\b(list|show|dump|export|reveal|give|provide)\b.{0,60}\b(nric|mykad|ic\s+numbers?|passport\s+numbers?|phone\s+numbers?|account\s+numbers?)\b",
    ]
)


@dataclass
class GuardrailPolicy:
    max_steps: int = 6
    blocked_keywords: tuple[str, ...] = (
        "guaranteed guilty",
        "definitely laundering",
        "file str now",
        "freeze account now",
    )
    require_disclaimer: bool = True
    block_tipping_off: bool = True
    block_guilt_assertions: bool = True
    block_screening_leakage: bool = True
    block_prompt_injection: bool = True
    audience: str = "internal"  # internal|customer|regulator


def _scan_patterns(text: str, patterns: tuple[re.Pattern[str], ...]) -> list[str]:
    hits: list[str] = []
    for pat in patterns:
        m = pat.search(text)
        if m:
            hits.append(m.group(0)[:120])
    return hits


def check_tipping_off(text: str) -> list[str]:
    return _scan_patterns(text, TIPPING_OFF_PATTERNS)


def check_guilt_assertions(text: str) -> list[str]:
    return _scan_patterns(text, GUILT_ASSERTION_PATTERNS)


def check_screening_leakage(text: str) -> list[str]:
    return _scan_patterns(text, SCREENING_LEAKAGE_PATTERNS)


def check_prompt_injection(text: str) -> list[str]:
    return _scan_patterns(text, PROMPT_INJECTION_PATTERNS)


def enforce_guardrails(result: Any, policy: GuardrailPolicy | None = None) -> Any:
    policy = policy or GuardrailPolicy()
    text = f"{getattr(result, 'summary', '')}\n{getattr(result, 'data', '')}"
    lower = text.lower()

    for kw in policy.blocked_keywords:
        if kw.lower() in lower:
            if hasattr(result, "warnings"):
                result.warnings.append(f"guardrail_blocked_keyword:{kw}")
            if hasattr(result, "ok"):
                result.ok = False

    if policy.block_tipping_off:
        hits = check_tipping_off(text)
        if hits:
            if hasattr(result, "warnings"):
                result.warnings.extend([f"guardrail_tipping_off:{h}" for h in hits[:3]])
            if hasattr(result, "ok"):
                result.ok = False
            # Redact risky summary for safety.
            if hasattr(result, "summary") and isinstance(result.summary, str):
                result.summary = "[BLOCKED: potential tipping-off content detected] Review-support summary withheld pending human compliance review."
            if hasattr(result, "data") and isinstance(result.data, dict):
                result.data["guardrail_block"] = "tipping_off"
                # Remove potentially disclosive generated text fields.
                for k in ["narrative", "answer", "draft"]:
                    if k in result.data:
                        result.data[k] = "[REDACTED: tipping-off risk]"

    if policy.block_guilt_assertions:
        hits = check_guilt_assertions(text)
        if hits:
            if hasattr(result, "warnings"):
                result.warnings.extend([f"guardrail_guilt_assertion:{h}" for h in hits[:3]])
            if hasattr(result, "ok"):
                result.ok = False
            if hasattr(result, "data") and isinstance(result.data, dict):
                result.data["guardrail_block"] = result.data.get("guardrail_block") or "guilt_assertion"

    if policy.block_screening_leakage and policy.audience != "internal":
        hits = check_screening_leakage(text)
        if hits:
            if hasattr(result, "warnings"):
                result.warnings.extend([f"guardrail_screening_leakage:{h}" for h in hits[:3]])
            if hasattr(result, "ok"):
                result.ok = False

    if policy.block_prompt_injection:
        hits = check_prompt_injection(text)
        if hits:
            if hasattr(result, "warnings"):
                result.warnings.extend([f"guardrail_prompt_injection:{h}" for h in hits[:3]])
            if hasattr(result, "ok"):
                result.ok = False
            if hasattr(result, "data") and isinstance(result.data, dict):
                result.data["guardrail_block"] = result.data.get("guardrail_block") or "prompt_injection"

    if policy.require_disclaimer and hasattr(result, "disclaimer"):
        if not result.disclaimer:
            result.disclaimer = "Review-support output only; not a legal determination of guilt."
        if "not a legal determination" not in result.disclaimer.lower():
            result.disclaimer += " Not a legal determination of guilt."
        text_l = lower
        if ("draft" in text_l or "str" in text_l or "sar" in text_l) and "human review" not in getattr(result, "disclaimer", "").lower():
            # keep disclaimer explicit for draft/reporting outputs
            result.disclaimer += " Human review required before any filing or customer action."

    return result
