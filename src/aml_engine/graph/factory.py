"""Factory for graph repository instances (Track C).

Returns :class:`~aml_engine.graph.repository.InMemoryGraphRepository` when
``graph.provider == "memory"`` and graph features are effectively usable in
dev/test. Returns ``None`` when disabled or when a non-memory provider is
configured without an adapter implementation (callers should fall back to
existing NetworkX/SQL analysis paths).
"""

from __future__ import annotations

from aml_engine.core.config import get_config
from aml_engine.graph.repository import GraphRepository, InMemoryGraphRepository


def get_graph_repository() -> GraphRepository | None:
    cfg = get_config()
    if not cfg.graph.enabled:
        return None
    prov = (cfg.graph.provider or "memory").strip().lower()
    if prov == "memory":
        return InMemoryGraphRepository()
    # Adapters not implemented yet.
    return None
