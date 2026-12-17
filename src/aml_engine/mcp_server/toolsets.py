"""MCP tool-scope definitions (capability absence model).

The MCP server can expose all read-only tools, but each agent/harness should
receive only the subset it needs. This module makes that split explicit and
testable so tool access is constrained by construction, not by prompt wording.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

# Tools exposed by the AML MCP server (read-only).
ALL_MCP_TOOLS: tuple[str, ...] = (
    "aml_capabilities",
    "list_alerts",
    "get_alert",
    "entity_risk",
    "search_evidence",
    "list_cases",
    "get_case",
    "transaction_for_account",
    "graph_status",
    "graph_evidence_subgraph",
    "config_status",
    "pgai_status",
    "list_agent_actions",
    "rag_query",
    "list_skills",
    "run_agent",
    "minimax_h3_status",
    "minimax_h3_prompt_guide",
    "minimax_h3_build_prompt",
    "minimax_h3_build_request",
    "platform_module_map",
    "workflow_start",
    "workflow_status",
    "governance_request_approval",
    "governance_decide_approval",
    "governance_list_approvals",
    "evidence_record_lineage",
    "evidence_list_lineage",
    "federation_discover",
)

# Conservative per-agent scopes. Unknown agents get no MCP tools by default.
AGENT_MCP_TOOL_SCOPES: dict[str, tuple[str, ...]] = {
    # Supervisor/orchestrator coordinates; it should not directly call domain tools.
    "supervisor": ("aml_capabilities", "list_skills", "run_agent"),
    "compliance_officer": (
        "aml_capabilities",
        "workflow_start",
        "workflow_status",
        "governance_request_approval",
        "governance_decide_approval",
        "governance_list_approvals",
        "evidence_record_lineage",
        "evidence_list_lineage",
        "federation_discover",
    ),
    "orchestrator": ("aml_capabilities", "list_skills", "run_agent"),
    "triage_agent": (
        "list_alerts",
        "get_alert",
        "entity_risk",
        "list_cases",
        "transaction_for_account",
        "graph_status",
    ),
    "graph_agent": (
        "graph_status",
        "graph_evidence_subgraph",
        "entity_risk",
        "transaction_for_account",
        "get_case",
    ),
    "rag_agent": (
        "search_evidence",
        "get_case",
        "list_cases",
        "rag_query",
        "list_skills",
        "minimax_h3_status",
        "minimax_h3_prompt_guide",
    ),
    "investigation_agent": (
        "list_alerts",
        "get_alert",
        "entity_risk",
        "search_evidence",
        "list_cases",
        "get_case",
        "transaction_for_account",
        "graph_evidence_subgraph",
        "rag_query",
    ),
    "report_agent": (
        "entity_risk",
        "search_evidence",
        "get_case",
        "list_alerts",
        "get_alert",
        "transaction_for_account",
        "rag_query",
    ),
    # Read-only admin/diagnostic client.
    "admin_mcp_client": ALL_MCP_TOOLS,
}

# Named server exposure profiles (env-driven). "all" preserves legacy behavior.
PROFILE_TOOL_SCOPES: dict[str, tuple[str, ...]] = {
    "all": ALL_MCP_TOOLS,
    "admin": ALL_MCP_TOOLS,
    "triage": (
        "aml_capabilities",
        "list_alerts",
        "get_alert",
        "entity_risk",
        "list_cases",
        "transaction_for_account",
        "graph_status",
    ),
    "graph": (
        "aml_capabilities",
        "graph_status",
        "graph_evidence_subgraph",
        "entity_risk",
        "transaction_for_account",
        "get_case",
    ),
    "rag": (
        "aml_capabilities",
        "search_evidence",
        "get_case",
        "list_cases",
        "rag_query",
        "list_skills",
    ),
    "investigation": (
        "aml_capabilities",
        "list_alerts",
        "get_alert",
        "entity_risk",
        "search_evidence",
        "list_cases",
        "get_case",
        "transaction_for_account",
        "graph_evidence_subgraph",
        "rag_query",
    ),
    "report": (
        "aml_capabilities",
        "entity_risk",
        "search_evidence",
        "get_case",
        "list_cases",
        "list_alerts",
        "get_alert",
        "transaction_for_account",
        "rag_query",
    ),
    "supervisor": ("aml_capabilities", "list_skills", "run_agent"),
}


@dataclass(frozen=True)
class MCPToolScope:
    agent_name: str
    allowed_tools: tuple[str, ...]
    denied_by_default: bool = True

    def allows(self, tool_name: str) -> bool:
        return tool_name in self.allowed_tools

    def to_dict(self) -> dict[str, object]:
        return {
            "agent_name": self.agent_name,
            "allowed_tools": list(self.allowed_tools),
            "denied_by_default": self.denied_by_default,
        }


def resolve_tool_scope(profile: str) -> MCPToolScope:
    name = (profile or "all").strip().lower() or "all"
    allowed = PROFILE_TOOL_SCOPES.get(name)
    if allowed is None:
        # Fail closed for unknown explicit profiles.
        return MCPToolScope(agent_name=name, allowed_tools=("aml_capabilities",), denied_by_default=True)
    return MCPToolScope(agent_name=name, allowed_tools=tuple(allowed), denied_by_default=True)


def get_agent_tool_scope(agent_name: str) -> MCPToolScope:
    allowed = AGENT_MCP_TOOL_SCOPES.get(agent_name, ())
    return MCPToolScope(agent_name=agent_name, allowed_tools=tuple(allowed), denied_by_default=True)


def filter_tools_for_agent(agent_name: str, tool_names: Iterable[str]) -> list[str]:
    allowed = set(get_agent_tool_scope(agent_name).allowed_tools)
    return [name for name in tool_names if name in allowed]


def describe_tool_scopes() -> dict[str, list[str]]:
    return {name: list(tools) for name, tools in AGENT_MCP_TOOL_SCOPES.items()}


def describe_profiles() -> dict[str, list[str]]:
    return {name: list(tools) for name, tools in PROFILE_TOOL_SCOPES.items()}
