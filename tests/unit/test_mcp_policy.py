from __future__ import annotations

from aml_engine.agentic.enforcement import evaluate_mcp_access
from aml_engine.agentic.policy import allowed_primitives, is_allowed, resolve_primitive_name
from aml_engine.mcp_server.toolsets import ALL_MCP_TOOLS, describe_tool_scopes, filter_tools_for_agent, get_agent_tool_scope


def test_policy_maps_legacy_and_structured_tool_names():
    assert resolve_primitive_name("list_alerts") == "primitive.list_alerts"
    assert resolve_primitive_name("graph_status") == "primitive.graph_status"
    assert resolve_primitive_name("minimax_h3_status") == "primitive.minimax_h3_status"
    assert is_allowed("analyst", "list_cases")
    assert is_allowed("analyst", "minimax_h3_build_request")
    assert not is_allowed("unknown_role", "list_cases")


def test_enforcement_denies_unknown_role_when_enabled(monkeypatch):
    monkeypatch.setenv("AML_AGENTIC_PRIMITIVES_ENABLED", "1")
    from aml_engine.core.config import get_config

    get_config.cache_clear()
    try:
        decision = evaluate_mcp_access("random_role", "list_alerts")
        assert decision.allowed is False
        assert decision.reason == "role_not_allowed"
    finally:
        get_config.cache_clear()


def test_enforcement_legacy_allow_when_disabled(monkeypatch):
    monkeypatch.setenv("AML_AGENTIC_PRIMITIVES_ENABLED", "0")
    from aml_engine.core.config import get_config

    get_config.cache_clear()
    try:
        decision = evaluate_mcp_access("random_role", "list_alerts")
        assert decision.allowed is True
        assert decision.reason == "agentic_primitives_disabled_legacy_allow"
    finally:
        get_config.cache_clear()


def test_tool_scopes_enforce_capability_absence():
    triage = get_agent_tool_scope("triage_agent")
    report = get_agent_tool_scope("report_agent")
    unknown = get_agent_tool_scope("unknown_agent")

    assert triage.allows("list_alerts")
    assert not triage.allows("search_evidence")  # not granted to triage in this scope
    assert report.allows("search_evidence")
    assert not report.allows("graph_evidence_subgraph")
    assert unknown.allowed_tools == ()

    filtered = filter_tools_for_agent("triage_agent", ALL_MCP_TOOLS)
    assert "list_alerts" in filtered
    assert "list_agent_actions" not in filtered


def test_scope_inventory_covers_registered_agents():
    scopes = describe_tool_scopes()
    for name in ("triage_agent", "graph_agent", "rag_agent", "investigation_agent", "report_agent"):
        assert name in scopes
        assert "aml_capabilities" not in scopes[name] or name in {"supervisor", "orchestrator"}
    assert "admin_mcp_client" in scopes
    assert set(allowed_primitives("analyst"))
