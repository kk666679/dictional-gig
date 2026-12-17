"""Knowledge graph substrate (blueprint Layer 0).

Interfaces and local DB-backed implementation for a financial-crime knowledge graph
with entity-resolution hooks, temporal/quantitative edge fields in models, and
evidence subgraph contracts.
"""

from __future__ import annotations

from aml_engine.graph.evidence import EvidenceSubgraph, extract_evidence_subgraph, extract_evidence_subgraph_stub
from aml_engine.graph.factory import get_graph_repository
from aml_engine.graph.models import GraphEdge, GraphNeighborhood, GraphNode
from aml_engine.graph.repository import DatabaseGraphRepository, GraphRepository, InMemoryGraphRepository

__all__ = [
    "DatabaseGraphRepository",
    "EvidenceSubgraph",
    "GraphEdge",
    "GraphNeighborhood",
    "GraphNode",
    "GraphRepository",
    "InMemoryGraphRepository",
    "extract_evidence_subgraph",
    "extract_evidence_subgraph_stub",
    "get_graph_repository",
]
