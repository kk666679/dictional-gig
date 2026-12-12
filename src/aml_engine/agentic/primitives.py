"""Investigation primitive contracts (blueprint Layer 1).

Defines evidence references and the standard result envelope for agentic
investigation steps. Implementations live in ``aml_engine.agentic.services``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Protocol


@dataclass(frozen=True)
class EvidenceRef:
    kind: Literal["finding", "transaction", "graph_node", "graph_edge", "graph_path", "document_chunk", "external"]
    ref_id: str
    note: str = ""


@dataclass
class PrimitiveResult:
    """Standard envelope for agentic primitives."""

    ok: bool
    primitive: str
    payload: dict[str, Any] = field(default_factory=dict)
    evidence: list[EvidenceRef] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    disclaimer: str = "Review-support output only; not a legal determination of guilt."

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "primitive": self.primitive,
            "payload": self.payload,
            "evidence": [{"kind": e.kind, "ref_id": e.ref_id, "note": e.note} for e in self.evidence],
            "warnings": list(self.warnings),
            "disclaimer": self.disclaimer,
        }


class AlertContextAssembler(Protocol):
    def assemble(self, alert_id: str) -> PrimitiveResult: ...
