"""Graph configuration validation (Track C).

Fail-fast rules when ``graph.enabled`` is true, especially under production/strict
security modes. ``provider=memory`` and ``provider=database`` are supported.
"""

from __future__ import annotations

from aml_engine.core.config import AppConfig, get_config


def validate_graph_config(config: AppConfig | None = None) -> list[str]:
    cfg = config or get_config()
    issues: list[str] = []
    if not cfg.graph.enabled:
        return issues

    prov = (cfg.graph.provider or "memory").strip().lower()
    if prov in {"memory", "database", "local", "sqlite", "postgres"}:
        pass
    elif prov in ("neo4j", "neptune", "kuzu"):
        if not (cfg.graph.uri or "").strip():
            issues.append(
                f"graph.enabled is true but graph.provider='{prov}' requires graph.uri (or AML_GRAPH_URI)."
            )
        issues.append(
            f"graph.provider='{prov}' is not supported by this build; use provider='database' or 'memory'."
        )
    else:
        issues.append(
            f"graph.enabled is true but graph.provider='{prov}' is unknown (use database, memory, neo4j, neptune, kuzu)."
        )

    if cfg.graph.evidence_max_hops < 1:
        issues.append("graph.evidence_max_hops must be >= 1 when graph is enabled.")
    if cfg.graph.evidence_max_nodes < 1:
        issues.append("graph.evidence_max_nodes must be >= 1 when graph is enabled.")
    if cfg.graph.evidence_max_edges < 1:
        issues.append("graph.evidence_max_edges must be >= 1 when graph is enabled.")

    strict = (
        cfg.security.strict_security
        or cfg.security.require_strong_jwt_secret
        or cfg.is_production
    )
    if strict and prov == "memory":
        issues.append(
            "graph.enabled with provider='memory' is an in-memory test mode; use provider='database' in strict/production."
        )

    return issues
