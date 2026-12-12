from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class AgentTask:
    goal: str
    case_id: str | None = None
    entity_id: str | None = None
    alert_id: int | None = None
    question: str | None = None
    context: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    agent: str
    ok: bool
    summary: str
    evidence: list[dict[str, Any]] = field(default_factory=list)
    data: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    disclaimer: str = "Review-support output only; not a legal determination of guilt."

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent": self.agent,
            "ok": self.ok,
            "summary": self.summary,
            "evidence": self.evidence,
            "data": self.data,
            "warnings": self.warnings,
            "disclaimer": self.disclaimer,
        }


class BaseAgent(Protocol):
    name: str
    description: str

    def run(self, task: AgentTask) -> AgentResult: ...
