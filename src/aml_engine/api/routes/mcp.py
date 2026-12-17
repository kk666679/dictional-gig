from __future__ import annotations

import os

from fastapi import APIRouter, Depends

from aml_engine.agentic.enforcement import evaluate_mcp_access
from aml_engine.agentic.policy import allowed_primitives
from aml_engine.core.config import get_config
from aml_engine.mcp_server.server import create_server
from aml_engine.mcp_server.toolsets import ALL_MCP_TOOLS, describe_tool_scopes
from aml_engine.security.auth import require_role

router = APIRouter(prefix="/mcp", tags=["mcp"])


@router.get("/status")
def mcp_status(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    cfg = get_config()
    server = create_server()
    role = "analyst"
    # Show capability inventory without exposing secrets.
    return {
        "server_name": os.getenv("AML_MCP_SERVER_NAME", "aml-transaction-intelligence"),
        "fastmcp_available": server is not None,
        "transport_defaults": {
            "default_transport": os.getenv("AML_MCP_TRANSPORT", "stdio"),
            "supported_transports": ["stdio", "sse", "streamable-http"],
            "command": "python -m aml_engine.mcp_server",
            "host": os.getenv("AML_MCP_HOST", "127.0.0.1"),
            "port": int(os.getenv("AML_MCP_PORT", "8765")),
        },
        "agentic_primitives_enabled": cfg.agentic.primitives_enabled,
        "require_action_log": cfg.agentic.require_action_log,
        "tool_count": len(ALL_MCP_TOOLS),
        "tools": list(ALL_MCP_TOOLS),
        "resources": [
            "aml://alerts/review-required",
            "aml://cases/open",
            "aml://config/status",
            "aml://graph/status",
            "aml://agent-actions/recent",
            "aml://minimax-h3/status",
        ],
        "prompts": ["triage_review", "investigation_summary", "draft_sar_narrative"],
        "module_servers": [
            "aml_engine.mcp_server.server (main, read-only primitives)",
            "aml_engine.mcp_server.modules.agentic.server",
            "aml_engine.mcp_server.modules.ai_gateway.server",
            "aml_engine.mcp_server.modules.aml.server",
            "aml_engine.mcp_server.modules.knowledge_graph.server",
            "aml_engine.mcp_server.modules.llm.server",
            "aml_engine.mcp_server.modules.ml.server",
            "aml_engine.mcp_server.modules.rag.server",
            "aml_engine.mcp_server.modules.skills.server",
            "aml_engine.mcp_server.modules.vector_db.server",
        ],
        "role_policy_probe": {
            "role": role,
            "allowed_primitives": allowed_primitives(role),
            "sample_access": {
                "list_alerts": evaluate_mcp_access(role, "list_alerts").to_dict(),
                "config_status": evaluate_mcp_access(role, "config_status").to_dict(),
            },
        },
        "per_agent_tool_scopes": describe_tool_scopes(),
        "notes": [
            "MCP tools are read-only; mutations remain authenticated API endpoints.",
            "When AML_AGENTIC_PRIMITIVES_ENABLED=0, enforcement is legacy-allow for rollout safety.",
            "Module MCP servers are available for specialized deployments; main server exposes the audited AML primitive surface.",
        ],
    }
