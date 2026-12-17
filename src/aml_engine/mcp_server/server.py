"""MCP server exposing read-only AML investigation primitives.

This server is a thin, audited adapter over `aml_engine.agentic.services`.
It must not perform regulatory actions or mutate case state.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path
from typing import Any

try:
    from fastmcp import FastMCP  # type: ignore
except Exception:  # pragma: no cover
    FastMCP = None

from aml_engine.agentic.enforcement import evaluate_mcp_access
from aml_engine.agentic.policy import allowed_primitives
from aml_engine.agentic.services import (
    primitive_config_status,
    primitive_entity_risk,
    primitive_get_alert,
    primitive_get_case,
    primitive_graph_evidence_subgraph,
    primitive_graph_status,
    primitive_list_agent_actions,
    primitive_list_alerts,
    primitive_list_cases,
    primitive_minimax_h3_status,
    primitive_minimax_h3_prompt_guide,
    primitive_minimax_h3_build_prompt,
    primitive_minimax_h3_build_request,
    primitive_pgai_status,
    primitive_search_evidence,
    primitive_transaction_for_account,
)
from aml_engine.agents.base import AgentTask
from aml_engine.agents.multi_agent import MultiAgentOrchestrator
from aml_engine.agents.registry import default_registry
from aml_engine.core.config import get_config
from aml_engine.core.logging import configure_logging
from aml_engine.mcp_server.audit import build_audit_sink, utc_now_iso
from aml_engine.mcp_server.guardrails import GuardrailPolicy
from aml_engine.mcp_server.settings import MCPServerSettings, get_server_settings
from aml_engine.mcp_server.toolsets import resolve_tool_scope
from aml_engine.database.connection import session_scope
from aml_engine.mcp_server.governance.approvals import ApprovalService
from aml_engine.mcp_server.governance.evidence import EvidenceLineageService
from aml_engine.mcp_server.orchestration.workflow_engine import WorkflowEngine
from aml_engine.mcp_server.security.gateway import SecurityGateway
from aml_engine.observability.agent_actions import log_agent_action
from aml_engine.rag.pipeline import RAGPipeline

logger = logging.getLogger(__name__)

DISCLAIMER = "Review-support output only; not a legal determination of guilt."


def _settings() -> MCPServerSettings:
    return get_server_settings()


def _server_name() -> str:
    return _settings().server_name


def _default_role() -> str:
    return _settings().default_role


def _default_actor() -> str:
    return _settings().default_actor


def _default_org() -> str:
    return _settings().default_org


def _deny_payload(tool_name: str, role: str) -> dict[str, Any]:
    decision = evaluate_mcp_access(role, tool_name)
    return {
        "ok": False,
        "error": "access_denied",
        "tool": tool_name,
        "primitive": decision.primitive,
        "role": decision.role,
        "reason": decision.reason,
        "disclaimer": DISCLAIMER,
    }


def _result_payload(result: Any) -> dict[str, Any]:
    payload = result.to_dict() if hasattr(result, "to_dict") else dict(result)
    payload.setdefault("disclaimer", DISCLAIMER)
    return payload


def _guardrail_block(tool_name: str, payload: Any, *, policy: GuardrailPolicy) -> dict[str, Any] | None:
    violations = policy.scan_payload(payload)
    if not violations:
        return None
    return {
        "ok": False,
        "error": "guardrail_blocked",
        "tool": tool_name,
        "violations": violations,
        "disclaimer": DISCLAIMER,
        "message": "Output blocked by AML guardrail. Rephrase with calibrated, non-disclosing language.",
    }


def _apply_output_guardrails(tool_name: str, payload: Any, *, settings: MCPServerSettings) -> Any:
    if not settings.enable_guardrails:
        return payload
    blocked = _guardrail_block(tool_name, payload, policy=GuardrailPolicy(max_output_chars=settings.max_tool_arg_chars))
    if blocked is not None:
        _record_jsonl_audit(
            settings,
            {
                "schema_version": "1.0",
                "event": "guardrail_block",
                "ts": utc_now_iso(),
                "tool": tool_name,
                "violations": blocked.get("violations", []),
            },
        )
        return blocked
    return payload


def _record_jsonl_audit(settings: MCPServerSettings, event: dict[str, Any]) -> None:
    try:
        sink = build_audit_sink(settings.audit_log_path or None)
        sink.record(event)
        sink.close()
    except Exception:
        logger.debug("mcp_jsonl_audit_write_failed", exc_info=True)


def _error_payload(tool_name: str, exc: Exception) -> dict[str, Any]:
    logger.exception("mcp_tool_failed tool=%s", tool_name)
    return {
        "ok": False,
        "error": "internal_error",
        "tool": tool_name,
        "message": str(exc),
        "disclaimer": DISCLAIMER,
    }


def _audit_tool_call(
    *,
    tool_name: str,
    status: str,
    role: str,
    org_id: str,
    actor: str,
    correlation_id: str | None,
    input_summary: dict[str, Any],
    output_summary: dict[str, Any],
) -> None:
    log_agent_action(
        org_id=org_id,
        correlation_id=correlation_id,
        agent_role=role,
        tool_name=tool_name,
        status=status,
        input_summary=input_summary,
        output_summary=output_summary,
        evidence_refs={"refs": []},
        actor=actor,
        strict=False,
    )


def _call_primitive(tool_name: str, fn, /, *args, role: str | None = None, actor: str | None = None, org_id: str | None = None, correlation_id: str | None = None, **kwargs):
    settings = _settings()
    resolved_role = (role or settings.default_role).strip() or "mcp_client"
    resolved_actor = (actor or settings.default_actor).strip() or "mcp"
    resolved_org = (org_id or settings.default_org).strip() or "default"
    decision = evaluate_mcp_access(resolved_role, tool_name)
    if not decision.allowed:
        logger.warning("mcp_access_denied tool=%s role=%s primitive=%s reason=%s", tool_name, decision.role, decision.primitive, decision.reason)
        denied = _deny_payload(tool_name, resolved_role)
        denied["correlation_id"] = correlation_id
        denied["org_id"] = resolved_org
        denied["actor"] = resolved_actor
        return denied
    try:
        res = fn(
            *args,
            **kwargs,
            agent_role=resolved_role,
            org_id=resolved_org,
            actor=resolved_actor,
            correlation_id=correlation_id,
        )
        payload = _result_payload(res)
        payload.setdefault("org_id", resolved_org)
        payload.setdefault("actor", resolved_actor)
        return _apply_output_guardrails(tool_name, payload, settings=settings)
    except Exception as exc:  # defensive: primitives should already envelope errors
        err = _error_payload(tool_name, exc)
        err["correlation_id"] = correlation_id
        err["org_id"] = resolved_org
        err["actor"] = resolved_actor
        return err


def _legacy_list(tool_name: str, key: str, fn, /, *args, **kwargs) -> list[dict] | list[Any]:
    payload = _call_primitive(tool_name, fn, *args, **kwargs)
    if not isinstance(payload, dict) or not payload.get("ok"):
        return []
    value = payload.get("payload", {}).get(key, [])
    return list(value) if isinstance(value, list) else []


def _legacy_dict(tool_name: str, fn, /, *args, **kwargs) -> dict[str, Any] | None:
    payload = _call_primitive(tool_name, fn, *args, **kwargs)
    if not isinstance(payload, dict) or not payload.get("ok"):
        return None
    data = payload.get("payload")
    return data if isinstance(data, dict) else None


def create_server(*, settings: MCPServerSettings | None = None) -> Any:
    if FastMCP is None:
        return None
    settings = settings or get_server_settings()
    scope = resolve_tool_scope(settings.profile)
    mcp = FastMCP(settings.server_name)

    def _tool_enabled(name: str) -> bool:
        return scope.allows(name)

    @mcp.tool()
    def aml_capabilities(role: str | None = None) -> dict[str, Any]:
        """List available MCP capabilities and policy-allowed primitives for a role."""
        resolved_role = (role or settings.default_role).strip() or "mcp_client"
        cfg = get_config()
        return {
            "ok": True,
            "server": settings.server_name,
            "role": resolved_role,
            "org_id": settings.default_org,
            "actor": settings.default_actor,
            "transport": settings.transport,
            "profile": scope.agent_name,
            "disclaimer": DISCLAIMER,
            "primitives_enabled": cfg.agentic.primitives_enabled,
            "allowed_primitives": allowed_primitives(resolved_role),
            "runtime": settings.to_safe_dict(),
            "tools": list(scope.allowed_tools),
            "resources": [
                "aml://alerts/review-required",
                "aml://cases/open",
                "aml://config/status",
                "aml://graph/status",
                "aml://minimax-h3/status",
                "aml://agent-actions/recent",
            ],
        }

    # Backward-compatible tools (legacy return shapes)
    if _tool_enabled("list_alerts"):
        @mcp.tool()
        def list_alerts(status: str = "REVIEW_REQUIRED", limit: int = 200, entity_id: str | None = None) -> list[dict]:
            """List alerts/findings (read-only, audited). Defaults to REVIEW_REQUIRED."""
            return _legacy_list("list_alerts", "alerts", primitive_list_alerts, status=status, limit=limit, entity_id=entity_id)

    if _tool_enabled("entity_risk"):
        @mcp.tool()
        def entity_risk(entity_id: str) -> dict | None:
            """Get latest risk assessment for an entity (read-only, audited)."""
            payload = _legacy_dict("entity_risk", primitive_entity_risk, entity_id)
            if not payload:
                return None
            if payload.get("assessment") is None:
                # preserve old behavior where missing assessment returned None-ish
                if payload.get("found") is False:
                    return None
                return None
            return payload.get("assessment")

    if _tool_enabled("search_evidence"):
        @mcp.tool()
        def search_evidence(case_id: str, query: str, top_k: int = 5) -> list[dict]:
            """Semantic search over case evidence (read-only, audited)."""
            return _legacy_list("search_evidence", "hits", primitive_search_evidence, case_id, query, top_k=top_k)

    if _tool_enabled("list_cases"):
        @mcp.tool()
        def list_cases(status: str | None = None, limit: int = 200) -> list[dict]:
            """List investigation cases (read-only, audited)."""
            return _legacy_list("list_cases", "cases", primitive_list_cases, limit=limit, status=status)

    if _tool_enabled("transaction_for_account"):
        @mcp.tool()
        def transaction_for_account(account: str, limit: int = 50) -> list[dict]:
            """List recent transactions for an account (read-only, audited)."""
            return _legacy_list("transaction_for_account", "transactions", primitive_transaction_for_account, account, limit=limit)

    # Structured/enhanced tools
    if _tool_enabled("get_alert"):
        @mcp.tool()
        def get_alert(finding_id: int) -> dict[str, Any]:
            """Get one alert/finding by ID (structured, audited)."""
            return _call_primitive("get_alert", primitive_get_alert, finding_id)

    if _tool_enabled("get_case"):
        @mcp.tool()
        def get_case(case_id: str, include_audit: bool = False, audit_limit: int = 25) -> dict[str, Any]:
            """Get one case with optional recent audit rows (structured, audited)."""
            return _call_primitive("get_case", primitive_get_case, case_id, include_audit=include_audit, audit_limit=audit_limit)

    if _tool_enabled("graph_status"):
        @mcp.tool()
        def graph_status() -> dict[str, Any]:
            """Return graph substrate status/validation (read-only, audited)."""
            return _call_primitive("graph_status", primitive_graph_status)

    if _tool_enabled("graph_evidence_subgraph"):
        @mcp.tool()
        def graph_evidence_subgraph(case_id: str | None = None, entity_id: str | None = None, hops: int | None = None) -> dict[str, Any]:
            """Return a bounded evidence subgraph/neighborhood shape for a case or entity."""
            return _call_primitive("graph_evidence_subgraph", primitive_graph_evidence_subgraph, case_id=case_id, entity_id=entity_id, hops=hops)

    if _tool_enabled("config_status"):
        @mcp.tool()
        def config_status() -> dict[str, Any]:
            """Return safe runtime config status (no secrets)."""
            return _call_primitive("config_status", primitive_config_status)

    if _tool_enabled("pgai_status"):
        @mcp.tool()
        def pgai_status() -> dict[str, Any]:
            """Return pgvector/pgai readiness status (safe, read-only)."""
            return _call_primitive("pgai_status", primitive_pgai_status)

    if _tool_enabled("list_agent_actions"):
        @mcp.tool()
        def list_agent_actions(limit: int = 50, agent_role_filter: str | None = None, tool_name_filter: str | None = None) -> dict[str, Any]:
            """List recent agent/tool action audit records (read-only, audited)."""
            return _call_primitive(
                "list_agent_actions",
                primitive_list_agent_actions,
                limit=limit,
                agent_role_filter=agent_role_filter,
                tool_name_filter=tool_name_filter,
            )

    if _tool_enabled("minimax_h3_status"):
        @mcp.tool()
        def minimax_h3_status() -> dict[str, Any]:
            """Inspect local MiniMax-H3 model assets/config contracts (no weights loaded)."""
            return _call_primitive("minimax_h3_status", primitive_minimax_h3_status)

    if _tool_enabled("minimax_h3_prompt_guide"):
        @mcp.tool()
        def minimax_h3_prompt_guide(name: str, max_chars: int = 12000) -> dict[str, Any]:
            """Read a MiniMax-H3 prompt-writing guide from local docs."""
            return _call_primitive("minimax_h3_prompt_guide", primitive_minimax_h3_prompt_guide, name, max_chars=max_chars)

    if _tool_enabled("minimax_h3_build_prompt"):
        @mcp.tool()
        def minimax_h3_build_prompt(task: str = "t2va", scene: str = "", duration_seconds: int = 10, aspect: str = "16:9", language: str = "English", visual_notes: str = "", audio_notes: str = "") -> dict[str, Any]:
            """Build a MiniMax-H3 prompt template (T2VA/I2VA/FL2VA) from local guide conventions."""
            return _call_primitive("minimax_h3_build_prompt", primitive_minimax_h3_build_prompt, task=task, scene=scene, duration_seconds=duration_seconds, aspect=aspect, language=language, visual_notes=visual_notes, audio_notes=audio_notes)

    if _tool_enabled("minimax_h3_build_request"):
        @mcp.tool()
        def minimax_h3_build_request(task: str, prompt: str, conditions: list[dict[str, Any]] | None = None, short_edge: int | None = None, aspect_ratio: str = "auto", duration_seconds: int = 10, seed: int = 0) -> dict[str, Any]:
            """Build a MiniMax-H3 generation request payload (script-contract shape)."""
            return _call_primitive("minimax_h3_build_request", primitive_minimax_h3_build_request, task=task, prompt=prompt, conditions=conditions or [], short_edge=short_edge, aspect_ratio=aspect_ratio, duration_seconds=duration_seconds, seed=seed)

    if _tool_enabled("rag_query"):
        @mcp.tool()
        def rag_query(case_id: str, question: str, k: int = 5) -> dict[str, Any]:
            """Answer a case question using the local RAG pipeline (read-only, audited)."""
            tool_name = "rag_query"
            role = settings.default_role
            org_id = settings.default_org
            actor = settings.default_actor
            decision = evaluate_mcp_access(role, tool_name)
            if not decision.allowed:
                denied = _deny_payload(tool_name, role)
                _audit_tool_call(
                    tool_name=tool_name,
                    status="denied",
                    role=role,
                    org_id=org_id,
                    actor=actor,
                    correlation_id=None,
                    input_summary={"case_id": case_id, "k": k, "question_chars": len(question or "")},
                    output_summary={"error": "access_denied", "reason": decision.reason},
                )
                return denied
            try:
                result = RAGPipeline().answer(case_id=case_id, question=question, k=k, use_llm=False).to_dict()
                payload = {"ok": True, "tool": tool_name, "payload": result, "disclaimer": DISCLAIMER, "org_id": org_id, "actor": actor}
                _audit_tool_call(
                    tool_name=tool_name,
                    status="ok",
                    role=role,
                    org_id=org_id,
                    actor=actor,
                    correlation_id=None,
                    input_summary={"case_id": case_id, "k": k, "question_chars": len(question or "")},
                    output_summary={"hits": len(result.get("retrieved", []) or []), "has_answer": bool(result.get("answer"))},
                )
                return _apply_output_guardrails(tool_name, payload, settings=settings)
            except Exception as exc:
                err = _error_payload(tool_name, exc)
                err["org_id"] = org_id
                err["actor"] = actor
                _audit_tool_call(
                    tool_name=tool_name,
                    status="error",
                    role=role,
                    org_id=org_id,
                    actor=actor,
                    correlation_id=None,
                    input_summary={"case_id": case_id, "k": k, "question_chars": len(question or "")},
                    output_summary={"error": type(exc).__name__},
                )
                return err

    if _tool_enabled("list_skills"):
        @mcp.tool()
        def list_skills() -> dict[str, Any]:
            """List available skill packages (metadata only)."""
            tool_name = "list_skills"
            role = settings.default_role
            org_id = settings.default_org
            actor = settings.default_actor
            decision = evaluate_mcp_access(role, tool_name)
            if not decision.allowed:
                denied = _deny_payload(tool_name, role)
                _audit_tool_call(
                    tool_name=tool_name,
                    status="denied",
                    role=role,
                    org_id=org_id,
                    actor=actor,
                    correlation_id=None,
                    input_summary={},
                    output_summary={"error": "access_denied", "reason": decision.reason},
                )
                return denied
            root = settings.project_root / "skills"
            items: list[dict[str, str]] = []
            if root.exists():
                for pth in sorted(root.glob("*/SKILL.md")):
                    items.append({"skill": pth.parent.name, "path": str(pth.relative_to(settings.project_root)).replace("\\", "/")})
            payload = {
                "ok": True,
                "tool": tool_name,
                "payload": {"skills": items, "count": len(items)},
                "disclaimer": DISCLAIMER,
                "org_id": org_id,
                "actor": actor,
            }
            _audit_tool_call(
                tool_name=tool_name,
                status="ok",
                role=role,
                org_id=org_id,
                actor=actor,
                correlation_id=None,
                input_summary={},
                output_summary={"count": len(items)},
            )
            return payload

    if _tool_enabled("platform_module_map"):
        @mcp.tool()
        def platform_module_map() -> dict[str, Any]:
            """Return AML engine module-to-API/MCP integration map (read-only, audited)."""
            tool_name = "platform_module_map"
            role = settings.default_role
            org_id = settings.default_org
            actor = settings.default_actor
            decision = evaluate_mcp_access(role, tool_name)
            if not decision.allowed:
                denied = _deny_payload(tool_name, role)
                _audit_tool_call(tool_name=tool_name, status="denied", role=role, org_id=org_id, actor=actor, correlation_id=None, input_summary={}, output_summary={"error": "access_denied", "reason": decision.reason})
                return denied
            cfg = get_config()
            payload = {
                "ok": True,
                "tool": tool_name,
                "disclaimer": DISCLAIMER,
                "org_id": org_id,
                "actor": actor,
                "payload": {
                    "generated_at": utc_now_iso(),
                    "api_mount": "/ (FastAPI app)",
                    "module_map": {
                        "core": {"api": ["/health", "/api/platform/status"], "mcp": ["config_status", "aml_capabilities"]},
                        "database": {"api": ["/api/platform/database", "all persistence-backed routes"], "mcp": ["list_*", "get_*", "search_evidence", "list_agent_actions"]},
                        "entities": {"api": ["/api/platform/entities/schemas", "/api/platform/validation/transactions"], "mcp": ["platform_module_map"]},
                        "validation": {"api": ["/api/platform/validation/transactions", "/transactions", "/api/scans/*"], "mcp": ["platform_module_map"]},
                        "ingestion": {"api": ["/api/platform/ingestion/parse", "/evidence/{case_id}/upload", "/rag/ingest/file"], "mcp": ["search_evidence", "rag_query"]},
                        "analysis": {"api": ["/api/platform/analysis/entity-resolution", "/api/platform/analysis/transaction-flow/{account_id}", "/api/scans/mule", "/api/scans/structuring", "/api/scans/layering"], "mcp": ["transaction_for_account", "entity_risk", "graph_evidence_subgraph"]},
                        "detection": {"api": ["/rules", "/rules/{rule_id}", "/api/platform/detection/rules", "/api/platform/detection/evaluate", "/alerts"], "mcp": ["list_alerts", "get_alert"]},
                        "risk": {"api": ["/api/platform/risk/score", "/api/dashboard/risk-distribution", "/api/dashboard/top-entities"], "mcp": ["entity_risk"]},
                        "graph": {"api": ["/graph/status", "/api/dashboard/flow-graph"], "mcp": ["graph_status", "graph_evidence_subgraph"]},
                        "reporting": {"api": ["/api/platform/reporting/status", "/exports/case/{case_id}", "/investigations/{cid}/str"], "mcp": ["get_case", "search_evidence"]},
                        "investigation": {"api": ["/investigations*", "/api/dashboard/insights"], "mcp": ["list_cases", "get_case"]},
                        "retrieval": {"api": ["/api/platform/retrieval/embed", "/evidence/{case_id}/search", "/evidence/status/pgai"], "mcp": ["search_evidence", "pgai_status"]},
                        "rag": {"api": ["/rag/status", "/rag/query", "/rag/ingest/*"], "mcp": ["rag_query", "search_evidence"]},
                        "intelligence": {"api": ["/api/intelligence/*"], "mcp": ["config_status"]},
                        "agentic": {"api": ["/agents/*", "/api/platform/status"], "mcp": ["aml_capabilities", "list_agent_actions", "run_agent"]},
                        "agents": {"api": ["/agents", "/agents/run", "/agents/run/{name}"], "mcp": ["run_agent", "list_skills"]},
                        "orchestration": {"api": ["/api/platform/orchestration/roles", "/agents/run"], "mcp": ["run_agent"]},
                        "harness": {"api": ["/api/platform/harness/guardrails/check"], "mcp": ["(guardrails applied on MCP outputs)"]},
                        "services": {"api": ["/minimax-h3/*"], "mcp": ["minimax_h3_status", "minimax_h3_prompt_guide", "minimax_h3_build_prompt", "minimax_h3_build_request"]},
                        "security": {"api": ["/auth/*", "all protected routes"], "mcp": ["aml_capabilities"]},
                        "cache": {"api": ["/api/platform/cache/status", "/api/platform/cache/get", "/api/platform/cache/set"], "mcp": ["platform_module_map"]},
                        "workers": {"api": ["/jobs/*", "/api/platform/workers/status"], "mcp": ["platform_module_map"]},
                        "integrations": {"api": ["/api/platform/integrations/s3/status", "/evidence/{case_id}/upload"], "mcp": ["platform_module_map"]},
                        "notifications": {"api": ["/api/platform/notifications/test"], "mcp": ["platform_module_map"]},
                        "observability": {"api": ["/metrics", "/api/platform/observability/summary", "/api/audit"], "mcp": ["list_agent_actions"]},
                        "mcp_server": {"api": ["/mcp/status"], "mcp": ["aml_capabilities", "platform_module_map"]},
                        "frontend": {"api": ["/", "/workbench", "/dashboard", "/login"], "mcp": []},
                        "api": {"api": ["all mounted routers"], "mcp": ["all MCP tools/resources"]},
                        "edd": {"api": ["/api/edd/*"], "mcp": ["list_cases", "get_case"]},
                        "str_tracking": {"api": ["/api/str/*"], "mcp": ["get_case"]},
                    },
                    "mcp_module_servers": [
                        "aml_engine.mcp_server.server",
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
                    "config": {"env": cfg.app.env, "agentic_primitives_enabled": cfg.agentic.primitives_enabled},
                },
            }
            _audit_tool_call(tool_name=tool_name, status="ok", role=role, org_id=org_id, actor=actor, correlation_id=None, input_summary={}, output_summary={"modules": len(payload["payload"]["module_map"])})
            return payload

    if _tool_enabled("workflow_start"):
        @mcp.tool()
        def workflow_start(workflow_type: str, state: dict[str, Any] | None = None) -> dict[str, Any]:
            """Start a persistent, checkpointed AML workflow (review-support only)."""
            tool_name = "workflow_start"
            role = settings.default_role
            org_id = settings.default_org
            actor = settings.default_actor
            try:
                context = SecurityGateway.authorize(role=role, org_id=org_id, actor=actor, tool_name=tool_name)
                with session_scope() as session:
                    result = WorkflowEngine(session).start(
                        org_id=context.org_id,
                        owner=context.actor,
                        workflow_type=workflow_type,
                        state=state or {},
                    )
                payload = {"ok": True, "tool": tool_name, "payload": result, "disclaimer": DISCLAIMER,
                           "org_id": org_id, "actor": actor}
                _audit_tool_call(tool_name=tool_name, status="ok", role=role, org_id=org_id, actor=actor,
                                 correlation_id=None, input_summary={"workflow_type": workflow_type},
                                 output_summary={"workflow_id": result["id"]})
                return _apply_output_guardrails(tool_name, payload, settings=settings)
            except Exception as exc:
                err = _error_payload(tool_name, exc)
                err["org_id"] = org_id
                err["actor"] = actor
                return err

    if _tool_enabled("workflow_status"):
        @mcp.tool()
        def workflow_status(workflow_id: str) -> dict[str, Any]:
            """Get tenant-scoped workflow and checkpoint state."""
            tool_name = "workflow_status"
            role = settings.default_role
            org_id = settings.default_org
            actor = settings.default_actor
            try:
                context = SecurityGateway.authorize(role=role, org_id=org_id, actor=actor, tool_name=tool_name)
                with session_scope() as session:
                    result = WorkflowEngine(session).get(org_id=context.org_id, workflow_id=workflow_id)
                if result is None:
                    raise LookupError("workflow not found")
                payload = {"ok": True, "tool": tool_name, "payload": result, "disclaimer": DISCLAIMER,
                           "org_id": org_id, "actor": actor}
                return _apply_output_guardrails(tool_name, payload, settings=settings)
            except Exception as exc:
                return _error_payload(tool_name, exc)

    if _tool_enabled("governance_request_approval"):
        @mcp.tool()
        def governance_request_approval(
            subject_type: str,
            subject_id: str,
            proposed_action: str,
            rationale: str,
            evidence_ids: list[int] | None = None,
            policy_version: str = "v1",
            model_version: str | None = None,
        ) -> dict[str, Any]:
            """Create a human-approval request; it does not execute the proposed action."""
            tool_name = "governance_request_approval"
            role = settings.default_role
            org_id = settings.default_org
            actor = settings.default_actor
            try:
                context = SecurityGateway.authorize(role=role, org_id=org_id, actor=actor, tool_name=tool_name)
                with session_scope() as session:
                    result = ApprovalService(session).request(
                        org_id=context.org_id,
                        subject_type=subject_type,
                        subject_id=subject_id,
                        proposed_action=proposed_action,
                        rationale=rationale,
                        evidence_ids=evidence_ids or [],
                        requested_by=context.actor,
                        policy_version=policy_version,
                        model_version=model_version,
                    )
                payload = {"ok": True, "tool": tool_name, "payload": result, "disclaimer": DISCLAIMER,
                           "org_id": org_id, "actor": actor}
                _audit_tool_call(tool_name=tool_name, status="ok", role=role, org_id=org_id, actor=actor,
                                 correlation_id=None, input_summary={"subject_type": subject_type, "subject_id": subject_id,
                                                                     "proposed_action": proposed_action},
                                 output_summary={"decision_id": result["id"], "status": result["status"]})
                return payload
            except Exception as exc:
                return _error_payload(tool_name, exc)

    if _tool_enabled("governance_decide_approval"):
        @mcp.tool()
        def governance_decide_approval(decision_id: int, approved: bool, review_rationale: str) -> dict[str, Any]:
            """Approve or reject a pending consequential-action request; identity comes from server settings."""
            tool_name = "governance_decide_approval"
            role = settings.default_role
            org_id = settings.default_org
            actor = settings.default_actor
            if role not in {"compliance_officer", "admin"}:
                return _deny_payload(tool_name, role)
            try:
                context = SecurityGateway.authorize(role=role, org_id=org_id, actor=actor, tool_name=tool_name)
                with session_scope() as session:
                    result = ApprovalService(session).decide(
                        org_id=context.org_id,
                        decision_id=decision_id,
                        approved=approved,
                        reviewed_by=context.actor,
                        review_rationale=review_rationale,
                    )
                payload = {"ok": True, "tool": tool_name, "payload": result, "disclaimer": DISCLAIMER,
                           "org_id": org_id, "actor": actor}
                return payload
            except Exception as exc:
                return _error_payload(tool_name, exc)

    if _tool_enabled("governance_list_approvals"):
        @mcp.tool()
        def governance_list_approvals(status: str | None = None, limit: int = 50) -> dict[str, Any]:
            """List tenant-scoped human approval requests."""
            tool_name = "governance_list_approvals"
            role = settings.default_role
            org_id = settings.default_org
            actor = settings.default_actor
            try:
                context = SecurityGateway.authorize(role=role, org_id=org_id, actor=actor, tool_name=tool_name)
                with session_scope() as session:
                    result = ApprovalService(session).list(org_id=context.org_id, status=status, limit=limit)
                return {"ok": True, "tool": tool_name, "payload": {"items": result, "total": len(result)},
                        "disclaimer": DISCLAIMER, "org_id": org_id, "actor": actor}
            except Exception as exc:
                return _error_payload(tool_name, exc)

    if _tool_enabled("evidence_record_lineage"):
        @mcp.tool()
        def evidence_record_lineage(
            result_type: str,
            result_id: str,
            source_type: str,
            source_id: str,
            transformation: str = "direct",
            policy_version: str = "v1",
            model_version: str | None = None,
            decision_id: int | None = None,
        ) -> dict[str, Any]:
            """Record an auditable source-to-result lineage edge."""
            tool_name = "evidence_record_lineage"
            role = settings.default_role
            org_id = settings.default_org
            actor = settings.default_actor
            try:
                context = SecurityGateway.authorize(role=role, org_id=org_id, actor=actor, tool_name=tool_name)
                with session_scope() as session:
                    result = EvidenceLineageService(session).record(
                        org_id=context.org_id,
                        result_type=result_type,
                        result_id=result_id,
                        source_type=source_type,
                        source_id=source_id,
                        transformation=transformation,
                        policy_version=policy_version,
                        model_version=model_version,
                        decision_id=decision_id,
                    )
                return {"ok": True, "tool": tool_name, "payload": result, "disclaimer": DISCLAIMER,
                        "org_id": org_id, "actor": actor}
            except Exception as exc:
                return _error_payload(tool_name, exc)

    if _tool_enabled("evidence_list_lineage"):
        @mcp.tool()
        def evidence_list_lineage(result_type: str, result_id: str) -> dict[str, Any]:
            """List tenant-scoped lineage records for a result."""
            tool_name = "evidence_list_lineage"
            role = settings.default_role
            org_id = settings.default_org
            actor = settings.default_actor
            try:
                context = SecurityGateway.authorize(role=role, org_id=org_id, actor=actor, tool_name=tool_name)
                with session_scope() as session:
                    result = EvidenceLineageService(session).list_for_result(
                        org_id=context.org_id,
                        result_type=result_type,
                        result_id=result_id,
                    )
                return {"ok": True, "tool": tool_name, "payload": {"items": result, "total": len(result)},
                        "disclaimer": DISCLAIMER, "org_id": org_id, "actor": actor}
            except Exception as exc:
                return _error_payload(tool_name, exc)

    if _tool_enabled("federation_discover"):
        @mcp.tool()
        def federation_discover(capability: str | None = None) -> dict[str, Any]:
            """Discover local federated MCP module capabilities (tenant-scoped metadata)."""
            tool_name = "federation_discover"
            role = settings.default_role
            org_id = settings.default_org
            actor = settings.default_actor
            context = SecurityGateway.authorize(role=role, org_id=org_id, actor=actor, tool_name=tool_name)
            modules = [
                {"name": "agentic", "endpoint": "local:aml_engine.mcp_server.modules.agentic", "capabilities": ["agents", "orchestration"], "healthy": True, "org_id": context.org_id},
                {"name": "aml", "endpoint": "local:aml_engine.mcp_server.modules.aml", "capabilities": ["alerts", "risk", "investigation"], "healthy": True, "org_id": context.org_id},
                {"name": "knowledge_graph", "endpoint": "local:aml_engine.mcp_server.modules.knowledge_graph", "capabilities": ["graph", "entity_resolution"], "healthy": True, "org_id": context.org_id},
                {"name": "rag", "endpoint": "local:aml_engine.mcp_server.modules.rag", "capabilities": ["retrieval", "evidence"], "healthy": True, "org_id": context.org_id},
                {"name": "ml", "endpoint": "local:aml_engine.mcp_server.modules.ml", "capabilities": ["risk_models", "prediction"], "healthy": True, "org_id": context.org_id},
                {"name": "ai_gateway", "endpoint": "local:aml_engine.mcp_server.modules.ai_gateway", "capabilities": ["model_routing", "fallback"], "healthy": True, "org_id": context.org_id},
            ]
            if capability:
                modules = [row for row in modules if capability in row["capabilities"]]
            return {"ok": True, "tool": tool_name, "payload": {"items": modules, "total": len(modules)},
                    "disclaimer": DISCLAIMER, "org_id": org_id, "actor": actor}

    if _tool_enabled("run_agent"):
        @mcp.tool()
        def run_agent(goal: str, agent_name: str | None = None, case_id: str | None = None, entity_id: str | None = None, question: str | None = None) -> dict[str, Any]:
            """Run a deterministic AML agent/orchestrator (review-support only, audited by agent runtime)."""
            tool_name = "run_agent"
            role = settings.default_role
            org_id = settings.default_org
            actor = settings.default_actor
            decision = evaluate_mcp_access(role, tool_name)
            if not decision.allowed:
                denied = _deny_payload(tool_name, role)
                _audit_tool_call(
                    tool_name=tool_name,
                    status="denied",
                    role=role,
                    org_id=org_id,
                    actor=actor,
                    correlation_id=None,
                    input_summary={"agent_name": agent_name, "case_id": case_id, "entity_id": entity_id, "has_question": bool(question), "goal_chars": len(goal or "")},
                    output_summary={"error": "access_denied", "reason": decision.reason},
                )
                return denied
            task = AgentTask(goal=goal, case_id=case_id, entity_id=entity_id, question=question, context={"source": "mcp", "org_id": org_id, "actor": actor})
            try:
                if agent_name:
                    reg = default_registry()
                    res = reg.get(agent_name).run(task).to_dict()
                    payload = {"ok": True, "tool": tool_name, "payload": {"mode": "single", "agent_name": agent_name, "result": res}, "disclaimer": DISCLAIMER, "org_id": org_id, "actor": actor}
                else:
                    res = MultiAgentOrchestrator().run(task).to_dict()
                    payload = {"ok": True, "tool": tool_name, "payload": {"mode": "orchestrated", "result": res}, "disclaimer": DISCLAIMER, "org_id": org_id, "actor": actor}
                _audit_tool_call(
                    tool_name=tool_name,
                    status="ok",
                    role=role,
                    org_id=org_id,
                    actor=actor,
                    correlation_id=None,
                    input_summary={"agent_name": agent_name, "case_id": case_id, "entity_id": entity_id, "has_question": bool(question), "goal_chars": len(goal or "")},
                    output_summary={"mode": payload["payload"]["mode"], "agent_name": agent_name},
                )
                return _apply_output_guardrails(tool_name, payload, settings=settings)
            except Exception as exc:
                err = _error_payload(tool_name, exc)
                err["org_id"] = org_id
                err["actor"] = actor
                _audit_tool_call(
                    tool_name=tool_name,
                    status="error",
                    role=role,
                    org_id=org_id,
                    actor=actor,
                    correlation_id=None,
                    input_summary={"agent_name": agent_name, "case_id": case_id, "entity_id": entity_id, "has_question": bool(question), "goal_chars": len(goal or "")},
                    output_summary={"error": type(exc).__name__},
                )
                return err

    # Resources (best-effort; FastMCP API may differ by version)
    if hasattr(mcp, "resource"):

        @mcp.resource("aml://alerts/review-required")
        def alerts_review_required_resource() -> str:
            """Review-required alerts snapshot."""
            payload = _call_primitive("list_alerts", primitive_list_alerts, status="REVIEW_REQUIRED", limit=100)
            return json.dumps(_apply_output_guardrails("resource:alerts/review-required", payload, settings=settings), default=str)

        @mcp.resource("aml://cases/open")
        def open_cases_resource() -> str:
            """Open cases snapshot."""
            payload = _call_primitive("list_cases", primitive_list_cases, status="OPEN", limit=100)
            return json.dumps(_apply_output_guardrails("resource:cases/open", payload, settings=settings), default=str)

        @mcp.resource("aml://config/status")
        def config_status_resource() -> str:
            """Safe runtime config status."""
            payload = _call_primitive("config_status", primitive_config_status)
            return json.dumps(_apply_output_guardrails("resource:config/status", payload, settings=settings), default=str)

        @mcp.resource("aml://graph/status")
        def graph_status_resource() -> str:
            """Graph substrate status."""
            payload = _call_primitive("graph_status", primitive_graph_status)
            return json.dumps(_apply_output_guardrails("resource:graph/status", payload, settings=settings), default=str)

        @mcp.resource("aml://minimax-h3/status")
        def minimax_h3_status_resource() -> str:
            """MiniMax-H3 runtime contract/capability status."""
            payload = _call_primitive("minimax_h3_status", primitive_minimax_h3_status)
            return json.dumps(_apply_output_guardrails("resource:minimax-h3/status", payload, settings=settings), default=str)

        @mcp.resource("aml://agent-actions/recent")
        def recent_agent_actions_resource() -> str:
            """Recent agent action audit records."""
            payload = _call_primitive("list_agent_actions", primitive_list_agent_actions, limit=25)
            return json.dumps(_apply_output_guardrails("resource:agent-actions/recent", payload, settings=settings), default=str)

    # Prompts (user-controlled templates; no side effects).
    if hasattr(mcp, "prompt"):

        @mcp.prompt()
        def triage_review(entity_id: str, alert_id: str = "") -> str:
            """Prompt template for analyst triage review."""
            return (
                "You are assisting an AML analyst with triage review. "
                "Use only available read-only evidence tools. Do not make legal determinations of guilt. "
                f"Entity: {entity_id}. Alert: {alert_id or 'n/a'}. "
                "Summarize risk indicators, supporting evidence IDs, data gaps, and recommended next review step."
            )

        @mcp.prompt()
        def investigation_summary(case_id: str, entity_id: str = "") -> str:
            """Prompt template for case investigation summary."""
            return (
                "Prepare a factual AML investigation summary for human review. "
                "Cite transaction IDs, alert IDs, case IDs, and evidence references where available. "
                "State uncertainty and data gaps clearly. Do not allege guilt or wrongdoing as fact. "
                f"Case: {case_id}. Entity: {entity_id or 'n/a'}."
            )

        @mcp.prompt()
        def draft_sar_narrative(case_id: str, entity_id: str) -> str:
            """Prompt template for SAR/STR draft narrative (human review required)."""
            return (
                "Draft a SAR/STR narrative for compliance officer review only. "
                "Use neutral, evidence-based language; include who/what/when/where/why/how from available records. "
                "Do not state or imply that a report has been filed. Do not instruct anyone to notify the customer. "
                "Do not make a legal determination of guilt. "
                f"Case: {case_id}. Subject entity: {entity_id}."
            )

    return mcp


# Backward-compatible module-level server object.
mcp = create_server()


def main(argv: list[str] | None = None) -> int:
    defaults = get_server_settings()
    parser = argparse.ArgumentParser(description="Run AML MCP server (read-only).")
    parser.add_argument("--transport", default=defaults.transport, help="FastMCP transport (default: stdio)")
    parser.add_argument("--host", default=defaults.host)
    parser.add_argument("--port", type=int, default=defaults.port)
    parser.add_argument("--log-level", default=defaults.log_level)
    parser.add_argument("--profile", default=defaults.profile, help="Tool exposure profile (all/triage/investigation/report/supervisor/graph/rag/admin)")
    parser.add_argument(
        "--init-db",
        action=argparse.BooleanOptionalAction,
        default=defaults.init_db,
        help="Initialize DB tables before serving (default: enabled).",
    )
    args = parser.parse_args(argv)

    # CLI overrides for this process (settings are env-driven elsewhere).
    os.environ["AML_MCP_TRANSPORT"] = str(args.transport)
    os.environ["AML_MCP_HOST"] = str(args.host)
    os.environ["AML_MCP_PORT"] = str(args.port)
    os.environ["AML_MCP_LOG_LEVEL"] = str(args.log_level)
    os.environ["AML_MCP_PROFILE"] = str(args.profile)

    configure_logging(args.log_level)
    if args.init_db:
        try:
            from aml_engine.database.init import init_db

            init_db()
        except Exception:
            logger.exception("mcp_db_init_failed")
            raise
    server = create_server()
    if server is None:
        raise SystemExit("fastmcp is not installed")
    run_kwargs: dict[str, Any] = {}
    transport = str(args.transport or "stdio")
    if transport != "stdio":
        run_kwargs["transport"] = transport
        run_kwargs["host"] = args.host
        run_kwargs["port"] = args.port
    settings = get_server_settings()
    logger.info(
        "mcp_server_starting transport=%s host=%s port=%s role=%s org_id=%s profile=%s init_db=%s",
        transport,
        args.host,
        args.port,
        settings.default_role,
        settings.default_org,
        settings.profile,
        args.init_db,
    )
    server.run(**run_kwargs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
