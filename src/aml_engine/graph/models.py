"""Graph schema types (conceptual).

Edges should carry temporal and quantitative attributes (amount, direction,
timestamp, channel, counterparty role) per blueprint. Concrete persistence is
handled by graph adapters.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal


NodeType = Literal["Person", "Company", "Account", "Wallet", "Asset", "Event", "Location"]


@dataclass(frozen=True)
class GraphNode:
    id: str
    type: NodeType
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class GraphEdge:
    src: str
    dst: str
    relationship: str
    properties: dict[str, Any] = field(default_factory=dict)
    # Recommended attrs (not enforced): amount, direction, timestamp, channel, counterparty_role
    occurred_at: datetime | None = None
    amount: float | None = None
    currency: str | None = None


@dataclass(frozen=True)
class GraphNeighborhood:
    """Bounded neighborhood view returned by adapters (read-only API surface)."""

    center_id: str
    hops: int
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    metadata: dict[str, Any] = field(default_factory=dict)
