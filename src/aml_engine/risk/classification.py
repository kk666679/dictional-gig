from __future__ import annotations

DEFAULT_THRESHOLDS = {"low": 0.30, "medium": 0.55, "high": 0.75}


def classify(score: float, thresholds: dict[str, float] | None = None) -> str:
    t = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    if score >= float(t["high"]):
        return "HIGH"
    if score >= float(t["medium"]):
        return "MEDIUM"
    if score >= float(t["low"]):
        return "LOW"
    return "MINIMAL"
