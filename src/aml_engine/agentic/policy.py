"""Agentic policy: role -> allowed primitive/tool names.

Enforcement is applied in primitive services and mirrored in MCP entrypoints.
This is a static allowlist scaffold; extend per deployment.
"""

from __future__ import annotations

from typing import FrozenSet

# Logical primitive names (prefix `primitive.` in services; MCP names also mapped below).
PRIMITIVE_NAMES: FrozenSet[str] = frozenset(
    {
        "primitive.list_alerts",
        "primitive.get_alert",
        "primitive.entity_risk",
        "primitive.search_evidence",
        "primitive.list_cases",
        "primitive.get_case",
        "primitive.transaction_for_account",
        "primitive.graph_status",
        "primitive.graph_evidence_subgraph",
        "primitive.config_status",
        "primitive.pgai_status",
        "primitive.list_agent_actions",
        "primitive.rag_query",
        "primitive.run_agent",
        "primitive.list_skills",
        "primitive.minimax_h3_status",
        "primitive.minimax_h3_prompt_guide",
        "primitive.minimax_h3_build_prompt",
        "primitive.minimax_h3_build_request",
        "primitive.platform_module_map",
        "primitive.workflow_start",
        "primitive.workflow_status",
        "primitive.governance_request_approval",
        "primitive.governance_decide_approval",
        "primitive.governance_list_approvals",
        "primitive.evidence_record_lineage",
        "primitive.evidence_list_lineage",
        "primitive.federation_discover",
    }
)

# Map MCP/legacy tool names to primitive equivalents for unified policy checks.
MCP_TO_PRIMITIVE: dict[str, str] = {
    "list_alerts": "primitive.list_alerts",
    "get_alert": "primitive.get_alert",
    "entity_risk": "primitive.entity_risk",
    "search_evidence": "primitive.search_evidence",
    "list_cases": "primitive.list_cases",
    "get_case": "primitive.get_case",
    "transaction_for_account": "primitive.transaction_for_account",
    "graph_status": "primitive.graph_status",
    "graph_evidence_subgraph": "primitive.graph_evidence_subgraph",
    "config_status": "primitive.config_status",
    "pgai_status": "primitive.pgai_status",
    "list_agent_actions": "primitive.list_agent_actions",
    "rag_query": "primitive.rag_query",
    "run_agent": "primitive.run_agent",
    "list_skills": "primitive.list_skills",
    "minimax_h3_status": "primitive.minimax_h3_status",
    "minimax_h3_prompt_guide": "primitive.minimax_h3_prompt_guide",
    "minimax_h3_build_prompt": "primitive.minimax_h3_build_prompt",
    "minimax_h3_build_request": "primitive.minimax_h3_build_request",
    "platform_module_map": "primitive.platform_module_map",
    "workflow_start": "primitive.workflow_start",
    "workflow_status": "primitive.workflow_status",
    "governance_request_approval": "primitive.governance_request_approval",
    "governance_decide_approval": "primitive.governance_decide_approval",
    "governance_list_approvals": "primitive.governance_list_approvals",
    "evidence_record_lineage": "primitive.evidence_record_lineage",
    "evidence_list_lineage": "primitive.evidence_list_lineage",
    "federation_discover": "primitive.federation_discover",
    # resources / aliases
    "alerts": "primitive.list_alerts",
    "cases": "primitive.list_cases",
}

# Default: read primitives for internal roles. Tighten per deployment.
ROLE_ALLOWED: dict[str, FrozenSet[str]] = {
    "analyst": frozenset(p for p in PRIMITIVE_NAMES if not p.startswith("primitive.governance_decide")),
    "compliance_officer": PRIMITIVE_NAMES,
    "admin": PRIMITIVE_NAMES,
    "mcp_client": PRIMITIVE_NAMES,
    "system": PRIMITIVE_NAMES,
}


def resolve_primitive_name(name: str) -> str:
    if name in PRIMITIVE_NAMES:
        return name
    if name in MCP_TO_PRIMITIVE:
        return MCP_TO_PRIMITIVE[name]
    return name


def is_allowed(role: str, primitive_or_mcp_name: str) -> bool:
    pname = resolve_primitive_name(primitive_or_mcp_name)
    allowed = ROLE_ALLOWED.get(role)
    if allowed is None:
        # Unknown role: deny by default for agentic paths (fail closed).
        return False
    return pname in allowed


def allowed_primitives(role: str) -> list[str]:
    allowed = ROLE_ALLOWED.get(role)
    if allowed is None:
        return []
    return sorted(allowed)
