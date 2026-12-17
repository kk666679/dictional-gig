"""Entity resolution hooks for the graph layer.

Blueprint: ER must happen **before** graph queries and agent reasoning.
This module defines a small interface; integrate with existing
``aml_engine.analysis.entity_resolution`` and external ER services later.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ResolvedEntity:
    canonical_id: str
    aliases: tuple[str, ...] = ()
    confidence: float = 1.0
    source: str = "heuristic"


class EntityResolverPort(Protocol):
    def resolve(self, raw_id: str, *, kind: str = "account") -> ResolvedEntity:
        ...
