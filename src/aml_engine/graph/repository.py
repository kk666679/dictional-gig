"""Graph repository abstractions and evidence extraction (blueprint Layer 0).

MCP resources should expose scoped reads (e.g. case evidence subgraphs,
bounded entity neighborhoods) — never open-ended arbitrary traversal from
untrusted callers without policy.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field
from typing import Any

from aml_engine.graph.models import GraphEdge, GraphNeighborhood, GraphNode


@dataclass
class EvidenceSubgraph:
    """Minimal contract for MCP resources like graph://case/{id}/evidence-subgraph."""

    case_id: str | None
    entity_id: str | None
    nodes: list[GraphNode] = field(default_factory=list)
    edges: list[GraphEdge] = field(default_factory=list)
    paths: list[list[str]] = field(default_factory=list)
    citations: list[dict[str, Any]] = field(default_factory=list)
    disclaimer: str = "Review evidence only; not a legal determination of guilt."

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "entity_id": self.entity_id,
            "nodes": [{"id": n.id, "type": n.type, "properties": n.properties} for n in self.nodes],
            "edges": [
                {
                    "src": e.src,
                    "dst": e.dst,
                    "relationship": e.relationship,
                    "properties": e.properties,
                    "occurred_at": e.occurred_at.isoformat() if e.occurred_at else None,
                    "amount": e.amount,
                    "currency": e.currency,
                }
                for e in self.edges
            ],
            "paths": self.paths,
            "citations": self.citations,
            "disclaimer": self.disclaimer,
        }


def extract_evidence_subgraph_stub(
    *, case_id: str | None = None, entity_id: str | None = None
) -> EvidenceSubgraph:
    """Stub until graph adapters + ER pipeline are wired.

    Callers should treat this as an empty-but-shaped placeholder.
    """
    return EvidenceSubgraph(
        case_id=case_id,
        entity_id=entity_id,
        citations=[{"kind": "stub", "message": "Graph evidence extraction not yet implemented."}],
    )


class GraphRepository(ABC):
    """Abstract graph store for AML relational context."""

    @abstractmethod
    def upsert_node(self, node: GraphNode) -> None:
        raise NotImplementedError

    @abstractmethod
    def upsert_edge(self, edge: GraphEdge) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_neighborhood(
        self, node_id: str, *, hops: int = 1, limit_nodes: int = 200, limit_edges: int = 500
    ) -> GraphNeighborhood:
        raise NotImplementedError

    @abstractmethod
    def find_paths(
        self,
        src_id: str,
        dst_id: str,
        *,
        max_hops: int = 4,
        limit: int = 20,
    ) -> list[list[str]]:
        """Return node-id paths (bounded). Adapters may return empty if unsupported."""
        raise NotImplementedError


class InMemoryGraphRepository(GraphRepository):
    """Dev/test stub: not for production scale or ER-correctness."""

    def __init__(self) -> None:
        self._nodes: dict[str, GraphNode] = {}
        self._edges: list[GraphEdge] = []

    def upsert_node(self, node: GraphNode) -> None:
        self._nodes[node.id] = node

    def upsert_edge(self, edge: GraphEdge) -> None:
        self._edges.append(edge)

    def get_neighborhood(
        self, node_id: str, *, hops: int = 1, limit_nodes: int = 200, limit_edges: int = 500
    ) -> GraphNeighborhood:
        if node_id not in self._nodes and not any(e.src == node_id or e.dst == node_id for e in self._edges):
            return GraphNeighborhood(center_id=node_id, hops=hops, nodes=[], edges=[], metadata={"stub": True})

        visited = {node_id}
        frontier = {node_id}
        for _ in range(max(0, hops)):
            nxt: set[str] = set()
            for e in self._edges:
                if e.src in frontier:
                    nxt.add(e.dst)
                if e.dst in frontier:
                    nxt.add(e.src)
            frontier = nxt - visited
            visited |= frontier
            if not frontier:
                break

        nodes = [self._nodes[nid] for nid in sorted(visited) if nid in self._nodes]
        edges = [
            e
            for e in self._edges
            if (e.src in visited and e.dst in visited) and (e.src == node_id or e.dst == node_id or hops >= 2)
        ][:limit_edges]
        return GraphNeighborhood(
            center_id=node_id,
            hops=hops,
            nodes=nodes[:limit_nodes],
            edges=edges,
            metadata={"stub": True, "note": "InMemoryGraphRepository is a dev stub only."},
        )

    def find_paths(
        self,
        src_id: str,
        dst_id: str,
        *,
        max_hops: int = 4,
        limit: int = 20,
    ) -> list[list[str]]:
        adj: dict[str, set[str]] = {}
        for e in self._edges:
            adj.setdefault(e.src, set()).add(e.dst)
            adj.setdefault(e.dst, set()).add(e.src)
        if src_id not in adj or dst_id not in adj:
            return []
        q: deque[list[str]] = deque([[src_id]])
        found: list[list[str]] = []
        while q and len(found) < limit:
            path = q.popleft()
            if len(path) - 1 > max_hops:
                continue
            if path[-1] == dst_id:
                found.append(path)
                continue
            for nb in adj.get(path[-1], set()):
                if nb in path:
                    continue
                q.append([*path, nb])
        return found
