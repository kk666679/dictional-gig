from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from aml_engine.risk.classification import DEFAULT_THRESHOLDS, classify


DISCLAIMER = "Review priority only; not a legal determination."


@dataclass
class RiskResult:
    entity_id: str
    score: float
    classification: str
    explanation: dict[str, Any] = field(default_factory=dict)


class AMLRiskScorer:
    def __init__(self, weights: dict[str, float] | None = None, thresholds: dict[str, float] | None = None):
        self.weights = weights or {}
        self.thresholds = {**DEFAULT_THRESHOLDS, **(thresholds or {})}

    def score(self, entity_id: str, findings: list[dict[str, Any]]) -> RiskResult:
        distinct: dict[str, dict[str, Any]] = {}
        for f in findings:
            if f.get("status") != "REVIEW_REQUIRED":
                continue
            rid = str(f.get("rule_id"))
            distinct.setdefault(rid, f)

        total = min(1.0, sum(float(self.weights.get(r, 0.0)) for r in distinct))
        cls = classify(total, self.thresholds)
        explanation = {
            "rule_hits": [
                {"rule_id": r, "weight": float(self.weights.get(r, 0.0)), "evidence": distinct[r].get("evidence", {})}
                for r in sorted(distinct)
            ],
            "summary": f"Score {total:.2f} from {len(findings)} finding(s).",
            "disclaimer": DISCLAIMER,
        }
        return RiskResult(entity_id=entity_id, score=round(total, 4), classification=cls, explanation=explanation)
