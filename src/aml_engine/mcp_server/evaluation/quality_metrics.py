from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EvaluationReport:
    name: str
    passed: int
    failed: int
    total: int
    pass_rate: float
    metrics: dict[str, float]

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "passed": self.passed,
            "failed": self.failed,
            "total": self.total,
            "pass_rate": self.pass_rate,
            "metrics": self.metrics,
            "disclaimer": "Evaluation support only; not a regulatory determination.",
        }
