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
