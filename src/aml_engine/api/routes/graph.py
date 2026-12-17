"""Graph substrate status (Track C)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from aml_engine.core.config import get_config
from aml_engine.graph.validation import validate_graph_config
from aml_engine.security.auth import require_role

router = APIRouter(prefix="/graph", tags=["graph"])


@router.get("/status")
def graph_status(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    cfg = get_config()
    issues = validate_graph_config(cfg)
    return {
        "enabled": cfg.graph.enabled,
        "provider": cfg.graph.provider,
        "evidence_max_hops": cfg.graph.evidence_max_hops,
        "evidence_max_nodes": cfg.graph.evidence_max_nodes,
        "evidence_max_edges": cfg.graph.evidence_max_edges,
        "validation_issues": issues,
        "repository_available": __import__("aml_engine.graph.factory", fromlist=["get_graph_repository"]).get_graph_repository()
        is not None,
    }
