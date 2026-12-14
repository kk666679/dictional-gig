from __future__ import annotations

import asyncio

import pytest

pytest.importorskip("fastmcp")

from aml_engine.database.init import init_db
from aml_engine.mcp_server.server import create_server


def _run(coro):
    return asyncio.run(coro)


def test_mcp_server_registers_expected_tools():
    server = create_server()
    assert server is not None
    from fastmcp import Client

    async def main():
        async with Client(server) as c:
            tools = await c.list_tools()
            return {t.name for t in tools}

    names = _run(main())
    expected = {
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
    }
    assert expected.issubset(names)


def test_mcp_server_registers_resources_and_prompts():
    server = create_server()
    assert server is not None
    from fastmcp import Client

    async def main():
        async with Client(server) as c:
            resources = await c.list_resources()
            prompts = await c.list_prompts()
            return (
                {str(r.uri) for r in resources},
                {p.name for p in prompts},
            )

    resource_uris, prompt_names = _run(main())
    assert "aml://alerts/review-required" in resource_uris
    assert "aml://cases/open" in resource_uris
    assert "aml://config/status" in resource_uris
    assert "aml://graph/status" in resource_uris
    assert "aml://agent-actions/recent" in resource_uris
    assert {"triage_review", "investigation_summary", "draft_sar_narrative"}.issubset(prompt_names)


def test_mcp_tools_callable_end_to_end():
    init_db()
    server = create_server()
    assert server is not None
    from fastmcp import Client

    async def main():
        async with Client(server) as c:
            caps = await c.call_tool("aml_capabilities", {})
            alerts = await c.call_tool("list_alerts", {"status": "REVIEW_REQUIRED", "limit": 10})
            cases = await c.call_tool("list_cases", {"limit": 10})
            graph = await c.call_tool("graph_status", {})
            cfg = await c.call_tool("config_status", {})
            missing_case = await c.call_tool("get_case", {"case_id": "DOES-NOT-EXIST"})
            return caps, alerts, cases, graph, cfg, missing_case

    caps, alerts, cases, graph, cfg, missing_case = _run(main())

    # FastMCP client returns CallToolResult; structured content/data may vary by version.
    def _payload(result):
        # fastmcp>=2 returns object with .data or .structured_content or .content
        for attr in ("data", "structured_content"):
            val = getattr(result, attr, None)
            if val is not None:
                return val
        content = getattr(result, "content", None)
        if content:
            # content is list of TextContent/...
            first = content[0]
            text = getattr(first, "text", None)
            if text:
                import json
                try:
                    return json.loads(text)
                except Exception:
                    return text
        return result

    caps_p = _payload(caps)
    alerts_p = _payload(alerts)
    cases_p = _payload(cases)
    graph_p = _payload(graph)
    cfg_p = _payload(cfg)
    missing_p = _payload(missing_case)

    assert isinstance(caps_p, dict)
    assert caps_p.get("ok") is True
    assert "list_alerts" in caps_p.get("tools", [])
    assert isinstance(alerts_p, list)
    assert isinstance(cases_p, list)
    assert isinstance(graph_p, dict)
    assert graph_p.get("ok") is True
    assert isinstance(cfg_p, dict)
    assert cfg_p.get("ok") is True
    assert isinstance(missing_p, dict)
    assert missing_p.get("ok") is True
    assert missing_p.get("payload", {}).get("found") is False
