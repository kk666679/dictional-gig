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


def _empty_subgraph(*, case_id: str | None, entity_id: str | None, reason: str) -> EvidenceSubgraph:
    return EvidenceSubgraph(
        case_id=case_id,
        entity_id=entity_id,
        citations=[{"kind": "info", "message": reason}],
    )


def extract_evidence_subgraph(
    *, case_id: str | None = None, entity_id: str | None = None, hops: int = 1, limit_nodes: int = 200, limit_edges: int = 500
) -> EvidenceSubgraph:
    """Build an evidence subgraph from persisted AML records.

    This is the local/default graph evidence path. It uses case/transaction/company/finding
    records already stored in the application database.
    """
    try:
        from sqlalchemy import or_, select

        from aml_engine.database.connection import session_scope
        from aml_engine.database.models import (
            CompanyModel,
            DetectionFindingModel,
            InvestigationCaseModel,
            RiskAssessmentModel,
            TransactionModel,
        )
    except Exception:
        return _empty_subgraph(case_id=case_id, entity_id=entity_id, reason="Graph evidence unavailable: database layer not initialized.")

    case_id = str(case_id).strip() if case_id else None
    entity_id = str(entity_id).strip() if entity_id else None
    if not case_id and not entity_id:
        return _empty_subgraph(case_id=case_id, entity_id=entity_id, reason="case_id or entity_id is required.")

    try:
        with session_scope() as s:
            case = s.get(InvestigationCaseModel, case_id) if case_id else None
            resolved_entity = entity_id or (case.entity_id if case else None)
            citations: list[dict[str, Any]] = []
            if case is not None:
                citations.append({"kind": "case", "ref_id": case.case_id, "note": "case_record"})
            if case_id and case is None:
                citations.append({"kind": "case", "ref_id": case_id, "note": "case_not_found"})

            node_map: dict[str, GraphNode] = {}
            edge_list: list[GraphEdge] = []

            def add_node(node: GraphNode) -> None:
                if node.id not in node_map and len(node_map) < max(1, limit_nodes):
                    node_map[node.id] = node

            def add_edge(edge: GraphEdge) -> None:
                if len(edge_list) < max(1, limit_edges):
                    edge_list.append(edge)

            center = resolved_entity or case_id or "unknown"
            add_node(GraphNode(id=center, type="Account", properties={"role": "center", "entity_id": resolved_entity, "case_id": case_id}))

            company = s.get(CompanyModel, resolved_entity) if resolved_entity else None
            if company is not None:
                add_node(
                    GraphNode(
                        id=company.company_id,
                        type="Company",
                        properties={
                            "name": company.company_name,
                            "registration_number": company.registration_number,
                            "business_type": company.business_type,
                            "merchant_id": company.merchant_id,
                            "risk_status": company.risk_status,
                            "suspected_gambling_link": company.suspected_gambling_link,
                            "owner_id": company.owner_id,
                        },
                    )
                )
                citations.append({"kind": "company", "ref_id": company.company_id, "note": "company_record"})
                if company.owner_id:
                    owner_id = f"owner:{company.owner_id}"
                    add_node(GraphNode(id=owner_id, type="Person", properties={"owner_id": company.owner_id}))
                    add_edge(GraphEdge(src=owner_id, dst=company.company_id, relationship="OWNS"))

            txns: list[TransactionModel] = []
            if resolved_entity:
                stmt = (
                    select(TransactionModel)
                    .where(
                        or_(
                            TransactionModel.source_account == resolved_entity,
                            TransactionModel.destination_account == resolved_entity,
                        )
                    )
                    .order_by(TransactionModel.transaction_time.desc())
                    .limit(max(1, limit_edges))
                )
                txns = list(s.scalars(stmt).all())
                if hops >= 2:
                    neighbor_accounts = {
                        t.destination_account if t.source_account == resolved_entity else t.source_account
                        for t in txns
                    }
                    neighbor_accounts.discard(resolved_entity)
                    if neighbor_accounts:
                        stmt2 = (
                            select(TransactionModel)
                            .where(
                                or_(
                                    TransactionModel.source_account.in_(list(neighbor_accounts)[:25]),
                                    TransactionModel.destination_account.in_(list(neighbor_accounts)[:25]),
                                )
                            )
                            .order_by(TransactionModel.transaction_time.desc())
                            .limit(max(1, limit_edges - len(txns)))
                        )
                        seen = {t.transaction_id for t in txns}
                        for t in s.scalars(stmt2).all():
                            if t.transaction_id not in seen:
                                txns.append(t)
                                seen.add(t.transaction_id)

            for t in txns:
                add_node(GraphNode(id=t.source_account, type="Account", properties={"account_id": t.source_account}))
                add_node(GraphNode(id=t.destination_account, type="Account", properties={"account_id": t.destination_account}))
                add_edge(
                    GraphEdge(
                        src=t.source_account,
                        dst=t.destination_account,
                        relationship="TRANSFERRED_TO",
                        properties={
                            "transaction_id": t.transaction_id,
                            "payment_channel": t.payment_channel,
                            "transaction_purpose": t.transaction_purpose,
                            "transaction_reference": t.transaction_reference,
                        },
                        occurred_at=t.transaction_time,
                        amount=float(t.amount),
                        currency=t.currency,
                    )
                )
                citations.append({"kind": "transaction", "ref_id": t.transaction_id, "note": "transaction_edge"})

            if resolved_entity:
                findings = list(
                    s.scalars(
                        select(DetectionFindingModel)
                        .where(DetectionFindingModel.entity_id == resolved_entity)
                        .order_by(DetectionFindingModel.id.desc())
                        .limit(50)
                    ).all()
                )
                for f in findings:
                    fid = f"finding:{f.id}"
                    add_node(
                        GraphNode(
                            id=fid,
                            type="Event",
                            properties={
                                "rule_id": f.rule_id,
                                "status": f.status,
                                "transaction_id": f.transaction_id,
                                "entity_id": f.entity_id,
                            },
                        )
                    )
                    add_edge(GraphEdge(src=resolved_entity, dst=fid, relationship="FLAGGED_BY"))
                    citations.append({"kind": "finding", "ref_id": str(f.id), "note": f.rule_id})

                risk = s.scalars(
                    select(RiskAssessmentModel)
                    .where(RiskAssessmentModel.entity_id == resolved_entity)
                    .order_by(RiskAssessmentModel.id.desc())
                ).first()
                if risk is not None:
                    rid = f"risk:{risk.id}"
                    add_node(
                        GraphNode(
                            id=rid,
                            type="Event",
                            properties={"score": float(risk.score), "classification": risk.classification},
                        )
                    )
                    add_edge(GraphEdge(src=resolved_entity, dst=rid, relationship="ASSESSED_AS"))
                    citations.append({"kind": "risk_assessment", "ref_id": str(risk.id), "note": "latest_risk"})

            paths: list[list[str]] = []
            if resolved_entity:
                for e in edge_list:
                    if e.relationship == "TRANSFERRED_TO" and (e.src == resolved_entity or e.dst == resolved_entity):
                        paths.append([e.src, e.dst])
                paths = paths[:20]

            if len(node_map) <= 1 and not edge_list:
                citations.append({"kind": "info", "message": "No persisted graph evidence found for the requested case/entity."})

            return EvidenceSubgraph(
                case_id=case_id,
                entity_id=resolved_entity,
                nodes=list(node_map.values()),
                edges=edge_list,
                paths=paths,
                citations=citations,
            )
    except Exception as exc:
        return _empty_subgraph(case_id=case_id, entity_id=entity_id, reason=f"Graph evidence lookup failed: {type(exc).__name__}")


def extract_evidence_subgraph_compat(
    *, case_id: str | None = None, entity_id: str | None = None
) -> EvidenceSubgraph:
    """Compatibility wrapper for older callers.

    Returns a DB-backed evidence subgraph when available.
    """
    return extract_evidence_subgraph(case_id=case_id, entity_id=entity_id)


# Backward-compatible alias; prefer extract_evidence_subgraph().
extract_evidence_subgraph_stub = extract_evidence_subgraph_compat


class GraphRepository(ABC):
    """Abstract graph store for AML relational context."""

    @abstractmethod
    def upsert_node(self, node: GraphNode) -> None:
        """Insert or update a graph node."""

    @abstractmethod
    def upsert_edge(self, edge: GraphEdge) -> None:
        """Insert or update a graph edge."""

    @abstractmethod
    def get_neighborhood(
        self, node_id: str, *, hops: int = 1, limit_nodes: int = 200, limit_edges: int = 500
    ) -> GraphNeighborhood:
        """Return a bounded neighborhood around a node."""

    @abstractmethod
    def find_paths(
        self,
        src_id: str,
        dst_id: str,
        *,
        max_hops: int = 4,
        limit: int = 20,
    ) -> list[list[str]]:
        """Return node-id paths (bounded)."""


class InMemoryGraphRepository(GraphRepository):
    """In-memory graph repository for tests/dev."""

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
            return GraphNeighborhood(center_id=node_id, hops=hops, nodes=[], edges=[], metadata={"repository": "memory", "empty": True})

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
            metadata={"repository": "memory"},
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


class DatabaseGraphRepository(GraphRepository):
    """Local graph repository backed by persisted AML records.

    This provides real graph evidence without requiring an external graph database.
    """

    def upsert_node(self, node: GraphNode) -> None:
        # Read-only projection over canonical AML tables; upserts are no-ops.
        return None

    def upsert_edge(self, edge: GraphEdge) -> None:
        # Read-only projection over canonical AML tables; upserts are no-ops.
        return None

    def get_neighborhood(
        self, node_id: str, *, hops: int = 1, limit_nodes: int = 200, limit_edges: int = 500
    ) -> GraphNeighborhood:
        subgraph = extract_evidence_subgraph(entity_id=node_id, hops=hops, limit_nodes=limit_nodes, limit_edges=limit_edges)
        return GraphNeighborhood(
            center_id=node_id,
            hops=hops,
            nodes=subgraph.nodes[:limit_nodes],
            edges=subgraph.edges[:limit_edges],
            metadata={"repository": "database", "citations": len(subgraph.citations)},
        )

    def find_paths(
        self,
        src_id: str,
        dst_id: str,
        *,
        max_hops: int = 4,
        limit: int = 20,
    ) -> list[list[str]]:
        subgraph = extract_evidence_subgraph(entity_id=src_id, hops=max(1, min(max_hops, 4)), limit_nodes=500, limit_edges=1000)
        adj: dict[str, set[str]] = {}
        for e in subgraph.edges:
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
