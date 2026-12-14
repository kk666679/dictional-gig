"""Factory for graph repository instances (Track C).

Returns a real database-backed repository for local/default deployments and an
in-memory repository for explicit in-memory mode. External graph providers
remain unsupported until a concrete adapter is implemented.
"""

from __future__ import annotations

from aml_engine.core.config import get_config
from aml_engine.graph.repository import DatabaseGraphRepository, GraphRepository, InMemoryGraphRepository


def get_graph_repository() -> GraphRepository | None:
    cfg = get_config()
    if not cfg.graph.enabled:
        return None
    prov = (cfg.graph.provider or "memory").strip().lower()
    if prov == "memory":
        return InMemoryGraphRepository()
    if prov in {"database", "local", "sqlite", "postgres"}:
        return DatabaseGraphRepository()
    # External graph adapters (neo4j/neptune/kuzu) are not implemented in this build.
    return None
