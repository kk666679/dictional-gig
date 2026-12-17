"""Investigation primitive services.

Thin wrappers around existing DB/read paths so MCP and agents call a single
audited seam. Action logging uses :func:`aml_engine.observability.agent_actions.log_agent_action`.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import desc, select

from aml_engine.agentic.primitives import EvidenceRef, PrimitiveResult
from aml_engine.core.config import config_status as _config_status
from aml_engine.core.config import get_config
from aml_engine.database.connection import session_scope
from aml_engine.database.models import (
    AuditLogModel,
    DetectionFindingModel,
    InvestigationCaseModel,
    RiskAssessmentModel,
    TransactionModel,
)
from aml_engine.database.models_agent import AgentActionLogModel
from aml_engine.graph.factory import get_graph_repository
from aml_engine.graph.repository import extract_evidence_subgraph
from aml_engine.graph.validation import validate_graph_config
from aml_engine.observability.agent_actions import log_agent_action
from aml_engine.retrieval.service import pgai_status as _pgai_status
from aml_engine.retrieval.service import search_evidence as _search_evidence


def _log(
    *,
    tool_name: str,
    agent_role: str,
    org_id: str,
    actor: str,
    correlation_id: str | None,
    status: str,
    input_summary: dict[str, Any],
    output_summary: dict[str, Any],
    evidence_refs: list[dict[str, Any]],
) -> None:
    strict = bool(get_config().agentic.require_action_log)
    log_agent_action(
        org_id=org_id,
        correlation_id=correlation_id,
        agent_role=agent_role,
        tool_name=tool_name,
        status=status,
        input_summary=input_summary,
        output_summary=output_summary,
        evidence_refs={"refs": evidence_refs},
        actor=actor,
        strict=strict,
    )


def _ok(
    tool: str,
    payload: dict[str, Any],
    *,
    evidence: list[EvidenceRef] | None = None,
    warnings: list[str] | None = None,
) -> PrimitiveResult:
    return PrimitiveResult(ok=True, primitive=tool, payload=payload, evidence=evidence or [], warnings=warnings or [])


def _err(tool: str, message: str, *, warnings: list[str] | None = None) -> PrimitiveResult:
    return PrimitiveResult(ok=False, primitive=tool, payload={"error": message}, warnings=warnings or [message])


def _clamp_limit(limit: int, *, default: int, max_limit: int) -> int:
    try:
        value = int(limit)
    except Exception:
        value = default
    return max(1, min(value, max_limit))


def _evidence_dicts(items: list[EvidenceRef]) -> list[dict[str, Any]]:
    return [{"kind": e.kind, "ref_id": e.ref_id, "note": e.note} for e in items]


def primitive_list_alerts(
    *,
    status: str = "REVIEW_REQUIRED",
    limit: int = 200,
    entity_id: str | None = None,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.list_alerts"
    lim = _clamp_limit(limit, default=200, max_limit=500)
    try:
        with session_scope() as s:
            stmt = select(DetectionFindingModel).order_by(desc(DetectionFindingModel.id))
            if status:
                stmt = stmt.where(DetectionFindingModel.status == status)
            if entity_id:
                stmt = stmt.where(DetectionFindingModel.entity_id == entity_id)
            rows = s.scalars(stmt.limit(lim)).all()
            items = [
                {
                    "id": r.id,
                    "rule_id": r.rule_id,
                    "transaction_id": r.transaction_id,
                    "entity_id": r.entity_id,
                    "status": r.status,
                    "severity": (r.evidence or {}).get("severity"),
                    "reason": (r.evidence or {}).get("reason"),
                    "evidence": r.evidence or {},
                    "triage_status": getattr(r, "triage_status", "NEW"),
                }
                for r in rows
            ]
        ev = [EvidenceRef(kind="finding", ref_id=str(i["id"])) for i in items[:100]]
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="ok",
            input_summary={"status": status, "limit": lim, "entity_id": entity_id},
            output_summary={"count": len(items)},
            evidence_refs=_evidence_dicts(ev),
        )
        return _ok(tool, {"alerts": items, "count": len(items)}, evidence=ev)
    except Exception as e:
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="error",
            input_summary={"status": status, "limit": lim, "entity_id": entity_id},
            output_summary={"error": type(e).__name__},
            evidence_refs=[],
        )
        return _err(tool, str(e))


def primitive_get_alert(
    finding_id: int,
    *,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.get_alert"
    try:
        with session_scope() as s:
            row = s.get(DetectionFindingModel, int(finding_id))
            if not row:
                _log(
                    tool_name=tool,
                    agent_role=agent_role,
                    org_id=org_id,
                    actor=actor,
                    correlation_id=correlation_id,
                    status="ok",
                    input_summary={"finding_id": finding_id},
                    output_summary={"found": False},
                    evidence_refs=[],
                )
                return _ok(tool, {"alert": None, "found": False}, warnings=["not_found"])
            item = {
                "id": row.id,
                "rule_id": row.rule_id,
                "transaction_id": row.transaction_id,
                "entity_id": row.entity_id,
                "status": row.status,
                "evidence": row.evidence or {},
                "triage_status": getattr(row, "triage_status", "NEW"),
                "triage_by": getattr(row, "triage_by", None),
                "triage_at": row.triage_at.isoformat() if getattr(row, "triage_at", None) else None,
                "triage_reason": getattr(row, "triage_reason", None),
            }
        ev = [EvidenceRef(kind="finding", ref_id=str(row.id))]
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="ok",
            input_summary={"finding_id": finding_id},
            output_summary={"found": True, "rule_id": row.rule_id},
            evidence_refs=_evidence_dicts(ev),
        )
        return _ok(tool, {"alert": item, "found": True}, evidence=ev)
    except Exception as e:
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="error",
            input_summary={"finding_id": finding_id},
            output_summary={"error": type(e).__name__},
            evidence_refs=[],
        )
        return _err(tool, str(e))


def primitive_entity_risk(
    entity_id: str,
    *,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.entity_risk"
    entity = str(entity_id or "").strip()
    if not entity:
        return _err(tool, "entity_id is required")
    try:
        with session_scope() as s:
            row = s.scalars(
                select(RiskAssessmentModel)
                .where(RiskAssessmentModel.entity_id == entity)
                .order_by(desc(RiskAssessmentModel.id))
            ).first()
            if not row:
                _log(
                    tool_name=tool,
                    agent_role=agent_role,
                    org_id=org_id,
                    actor=actor,
                    correlation_id=correlation_id,
                    status="ok",
                    input_summary={"entity_id": entity},
                    output_summary={"found": False},
                    evidence_refs=[],
                )
                return _ok(tool, {"entity_id": entity, "assessment": None, "found": False}, warnings=["no_assessment"])
            payload = {
                "entity_id": row.entity_id,
                "assessment_id": row.id,
                "score": float(row.score),
                "classification": row.classification,
                "explanation": row.explanation or {},
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            row_id = row.id
            row_classification = row.classification
        ev = [EvidenceRef(kind="external", ref_id=f"risk_assessment:{row_id}", note="latest_risk_assessment")]
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="ok",
            input_summary={"entity_id": entity},
            output_summary={"found": True, "classification": row_classification},
            evidence_refs=_evidence_dicts(ev),
        )
        return _ok(tool, {"entity_id": entity, "assessment": payload, "found": True}, evidence=ev)
    except Exception as e:
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="error",
            input_summary={"entity_id": entity},
            output_summary={"error": type(e).__name__},
            evidence_refs=[],
        )
        return _err(tool, str(e))


def primitive_list_cases(
    *,
    limit: int = 200,
    status: str | None = None,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.list_cases"
    lim = _clamp_limit(limit, default=200, max_limit=500)
    try:
        with session_scope() as s:
            stmt = select(InvestigationCaseModel).order_by(desc(InvestigationCaseModel.created_at))
            if status:
                stmt = stmt.where(InvestigationCaseModel.status == status)
            rows = s.scalars(stmt.limit(lim)).all()
            items = [
                {
                    "case_id": r.case_id,
                    "entity_id": r.entity_id,
                    "status": r.status,
                    "notes": r.notes,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                    "updated_at": r.updated_at.isoformat() if r.updated_at else None,
                }
                for r in rows
            ]
        ev = [EvidenceRef(kind="external", ref_id=f"case:{i['case_id']}") for i in items[:200]]
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="ok",
            input_summary={"limit": lim, "status": status},
            output_summary={"count": len(items)},
            evidence_refs=_evidence_dicts(ev),
        )
        return _ok(tool, {"cases": items, "count": len(items)}, evidence=ev)
    except Exception as e:
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="error",
            input_summary={"limit": lim, "status": status},
            output_summary={"error": type(e).__name__},
            evidence_refs=[],
        )
        return _err(tool, str(e))


def primitive_get_case(
    case_id: str,
    *,
    include_audit: bool = False,
    audit_limit: int = 25,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.get_case"
    cid = str(case_id or "").strip()
    if not cid:
        return _err(tool, "case_id is required")
    lim = _clamp_limit(audit_limit, default=25, max_limit=200)
    try:
        with session_scope() as s:
            row = s.get(InvestigationCaseModel, cid)
            if not row:
                _log(
                    tool_name=tool,
                    agent_role=agent_role,
                    org_id=org_id,
                    actor=actor,
                    correlation_id=correlation_id,
                    status="ok",
                    input_summary={"case_id": cid},
                    output_summary={"found": False},
                    evidence_refs=[],
                )
                return _ok(tool, {"case": None, "found": False}, warnings=["not_found"])
            item = {
                "case_id": row.case_id,
                "entity_id": row.entity_id,
                "status": row.status,
                "notes": row.notes,
                "created_at": row.created_at.isoformat() if row.created_at else None,
                "updated_at": row.updated_at.isoformat() if row.updated_at else None,
            }
            audit: list[dict[str, Any]] = []
            if include_audit:
                rows = s.scalars(
                    select(AuditLogModel).where(AuditLogModel.case_id == cid).order_by(desc(AuditLogModel.id)).limit(lim)
                ).all()
                audit = [
                    {
                        "id": r.id,
                        "action": r.action,
                        "actor": r.actor,
                        "detail": r.detail or {},
                        "created_at": r.created_at.isoformat() if r.created_at else None,
                    }
                    for r in rows
                ]
        ev = [EvidenceRef(kind="external", ref_id=f"case:{cid}")]
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="ok",
            input_summary={"case_id": cid, "include_audit": include_audit, "audit_limit": lim},
            output_summary={"found": True, "audit_count": len(audit)},
            evidence_refs=_evidence_dicts(ev),
        )
        return _ok(tool, {"case": item, "audit": audit, "found": True}, evidence=ev)
    except Exception as e:
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="error",
            input_summary={"case_id": cid, "include_audit": include_audit},
            output_summary={"error": type(e).__name__},
            evidence_refs=[],
        )
        return _err(tool, str(e))


def primitive_transaction_for_account(
    account: str,
    limit: int = 50,
    *,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.transaction_for_account"
    acct = str(account or "").strip()
    if not acct:
        return _err(tool, "account is required")
    lim = _clamp_limit(limit, default=50, max_limit=200)
    try:
        with session_scope() as s:
            rows = s.scalars(
                select(TransactionModel)
                .where((TransactionModel.source_account == acct) | (TransactionModel.destination_account == acct))
                .order_by(desc(TransactionModel.transaction_time))
                .limit(lim)
            ).all()
            out = [
                {
                    "transaction_id": t.transaction_id,
                    "source_account": t.source_account,
                    "destination_account": t.destination_account,
                    "amount": float(t.amount),
                    "currency": t.currency,
                    "transaction_time": t.transaction_time.isoformat() if t.transaction_time else None,
                    "transaction_purpose": t.transaction_purpose,
                    "payment_channel": t.payment_channel,
                    "transaction_reference": t.transaction_reference,
                    "merchant_id": t.merchant_id,
                }
                for t in rows
            ]
        ev = [EvidenceRef(kind="transaction", ref_id=str(x["transaction_id"])) for x in out[:100]]
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="ok",
            input_summary={"account": acct, "limit": lim},
            output_summary={"count": len(out)},
            evidence_refs=_evidence_dicts(ev),
        )
        return _ok(tool, {"transactions": out, "account": acct, "count": len(out)}, evidence=ev)
    except Exception as e:
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="error",
            input_summary={"account": acct, "limit": lim},
            output_summary={"error": type(e).__name__},
            evidence_refs=[],
        )
        return _err(tool, str(e))


def primitive_search_evidence(
    case_id: str,
    query: str,
    top_k: int = 5,
    *,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.search_evidence"
    cid = str(case_id or "").strip()
    q = str(query or "").strip()
    if not cid:
        return _err(tool, "case_id is required")
    if not q:
        return _err(tool, "query is required")
    k = _clamp_limit(top_k, default=5, max_limit=50)
    try:
        hits = _search_evidence(cid, q, k=k)
        ev = [
            EvidenceRef(kind="document_chunk", ref_id=str(h.get("id")), note=str(h.get("source_name", ""))[:120])
            for h in hits
            if h.get("id") is not None
        ]
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="ok",
            input_summary={"case_id": cid, "top_k": k, "query_chars": len(q)},
            output_summary={"hits": len(hits)},
            evidence_refs=_evidence_dicts(ev),
        )
        return _ok(tool, {"hits": hits, "case_id": cid, "count": len(hits)}, evidence=ev)
    except Exception as e:
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="error",
            input_summary={"case_id": cid, "top_k": k, "query_chars": len(q)},
            output_summary={"error": type(e).__name__},
            evidence_refs=[],
        )
        return _err(tool, str(e))


def primitive_graph_status(
    *,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.graph_status"
    try:
        cfg = get_config()
        issues = validate_graph_config(cfg)
        repo = get_graph_repository()
        payload = {
            "enabled": cfg.graph.enabled,
            "provider": cfg.graph.provider,
            "evidence_max_hops": cfg.graph.evidence_max_hops,
            "evidence_max_nodes": cfg.graph.evidence_max_nodes,
            "evidence_max_edges": cfg.graph.evidence_max_edges,
            "validation_issues": issues,
            "repository_available": repo is not None,
        }
        _log(
            tool_name=tool,
            agent_role=agent_role,
            org_id=org_id,
            actor=actor,
            correlation_id=correlation_id,
            status="ok",
            input_summary={},
            output_summary={"enabled": cfg.graph.enabled, "provider": cfg.graph.provider, "issue_count": len(issues)},
            evidence_refs=[],
        )
        return _ok(tool, payload)
    except Exception as e:
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="error", input_summary={}, output_summary={"error": type(e).__name__}, evidence_refs=[])
        return _err(tool, str(e))


def primitive_graph_evidence_subgraph(
    *,
    case_id: str | None = None,
    entity_id: str | None = None,
    hops: int | None = None,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.graph_evidence_subgraph"
    if not case_id and not entity_id:
        return _err(tool, "case_id or entity_id is required")
    try:
        cfg = get_config()
        repo = get_graph_repository()
        max_hops = _clamp_limit(
            hops if hops is not None else cfg.graph.evidence_max_hops,
            default=1,
            max_limit=max(1, cfg.graph.evidence_max_hops),
        )
        if repo is None:
            subgraph = extract_evidence_subgraph(case_id=case_id, entity_id=entity_id, hops=max_hops, limit_nodes=cfg.graph.evidence_max_nodes, limit_edges=cfg.graph.evidence_max_edges)
            payload = subgraph.to_dict()
            payload["mode"] = "database_fallback"
            ev = [EvidenceRef(kind="external", ref_id=str(case_id or entity_id), note="db_backed_evidence_subgraph")]
            _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
                 status="ok", input_summary={"case_id": case_id, "entity_id": entity_id, "hops": max_hops},
                 output_summary={"mode": "database_fallback", "node_count": len(subgraph.nodes), "edge_count": len(subgraph.edges)}, evidence_refs=_evidence_dicts(ev))
            return _ok(tool, payload, evidence=ev, warnings=["graph_repository_unavailable_using_db_fallback"])

        center = entity_id or case_id or "unknown"
        neighborhood = repo.get_neighborhood(center, hops=max_hops, limit_nodes=cfg.graph.evidence_max_nodes, limit_edges=cfg.graph.evidence_max_edges)
        paths: list[list[str]] = []
        if entity_id and case_id:
            try:
                paths = repo.find_paths(entity_id, case_id, max_hops=max_hops, limit=20)
            except Exception:
                paths = []
        payload = {
            "case_id": case_id,
            "entity_id": entity_id,
            "mode": "repository_neighborhood",
            "center_id": neighborhood.center_id,
            "hops": neighborhood.hops,
            "nodes": [{"id": n.id, "type": n.type, "properties": n.properties} for n in neighborhood.nodes],
            "edges": [
                {
                    "src": e.src,
                    "dst": e.dst,
                    "relationship": e.relationship,
                    "properties": e.properties,
                    "occurred_at": e.occurred_at.isoformat() if e.occurred_at else None,
                    "amount": e.amount,
                    "currency": e.currency,
                }
                for e in neighborhood.edges
            ],
            "paths": paths,
            "citations": [{"kind": "graph_node", "ref_id": n.id} for n in neighborhood.nodes[:25]],
            "metadata": neighborhood.metadata,
            "disclaimer": "Review evidence only; not a legal determination of guilt.",
        }
        if not neighborhood.nodes and not neighborhood.edges:
            fallback = extract_evidence_subgraph(case_id=case_id, entity_id=entity_id, hops=max_hops, limit_nodes=cfg.graph.evidence_max_nodes, limit_edges=cfg.graph.evidence_max_edges)
            payload["fallback"] = fallback.to_dict()
            payload["mode"] = "repository_empty_db_fallback"
        ev = [EvidenceRef(kind="graph_node", ref_id=center, note="neighborhood_center")]
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="ok", input_summary={"case_id": case_id, "entity_id": entity_id, "hops": max_hops},
             output_summary={"node_count": len(neighborhood.nodes), "edge_count": len(neighborhood.edges), "mode": payload.get("mode")},
             evidence_refs=_evidence_dicts(ev))
        return _ok(tool, payload, evidence=ev)
    except Exception as e:
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="error", input_summary={"case_id": case_id, "entity_id": entity_id},
             output_summary={"error": type(e).__name__}, evidence_refs=[])
        return _err(tool, str(e))


def primitive_config_status(
    *,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.config_status"
    try:
        payload = _config_status()
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="ok", input_summary={}, output_summary={"keys": sorted(payload.keys())}, evidence_refs=[])
        return _ok(tool, payload)
    except Exception as e:
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="error", input_summary={}, output_summary={"error": type(e).__name__}, evidence_refs=[])
        return _err(tool, str(e))


def primitive_pgai_status(
    *,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.pgai_status"
    try:
        payload = _pgai_status()
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="ok", input_summary={}, output_summary={"dialect": payload.get("dialect")}, evidence_refs=[])
        return _ok(tool, payload)
    except Exception as e:
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="error", input_summary={}, output_summary={"error": type(e).__name__}, evidence_refs=[])
        return _err(tool, str(e))


def primitive_list_agent_actions(
    *,
    limit: int = 50,
    agent_role_filter: str | None = None,
    tool_name_filter: str | None = None,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.list_agent_actions"
    lim = _clamp_limit(limit, default=50, max_limit=200)
    try:
        with session_scope() as s:
            stmt = select(AgentActionLogModel).order_by(desc(AgentActionLogModel.id))
            if agent_role_filter:
                stmt = stmt.where(AgentActionLogModel.agent_role == agent_role_filter)
            if tool_name_filter:
                stmt = stmt.where(AgentActionLogModel.tool_name == tool_name_filter)
            if org_id:
                stmt = stmt.where(AgentActionLogModel.org_id == org_id)
            rows = s.scalars(stmt.limit(lim)).all()
            items = [
                {
                    "id": r.id,
                    "org_id": r.org_id,
                    "correlation_id": r.correlation_id,
                    "agent_role": r.agent_role,
                    "tool_name": r.tool_name,
                    "status": r.status,
                    "actor": r.actor,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                    "input_summary": r.input_summary or {},
                    "output_summary": r.output_summary or {},
                    "evidence_refs": r.evidence_refs or {},
                }
                for r in rows
            ]
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="ok", input_summary={"limit": lim, "agent_role_filter": agent_role_filter, "tool_name_filter": tool_name_filter},
             output_summary={"count": len(items)}, evidence_refs=[])
        return _ok(tool, {"actions": items, "count": len(items)})
    except Exception as e:
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="error", input_summary={"limit": lim}, output_summary={"error": type(e).__name__}, evidence_refs=[])
        return _err(tool, str(e))

def primitive_minimax_h3_status(
    *,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.minimax_h3_status"
    try:
        from aml_engine.services.minimax_h3 import local_capabilities

        payload = local_capabilities()
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="ok", input_summary={}, output_summary={"exists": payload.get("exists"), "components": len((payload.get("model_index") or {}).get("components") or {})}, evidence_refs=[])
        return _ok(tool, payload)
    except Exception as e:
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="error", input_summary={}, output_summary={"error": type(e).__name__}, evidence_refs=[])
        return _err(tool, str(e))


def primitive_minimax_h3_prompt_guide(
    name: str,
    *,
    max_chars: int = 12000,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.minimax_h3_prompt_guide"
    try:
        from aml_engine.services.minimax_h3 import prompt_guide

        payload = prompt_guide(name, max_chars=_clamp_limit(max_chars, default=12000, max_limit=50000))
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="ok", input_summary={"name": name, "max_chars": max_chars}, output_summary={"name": payload.get("name"), "truncated": payload.get("truncated")}, evidence_refs=[])
        return _ok(tool, payload)
    except FileNotFoundError:
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="ok", input_summary={"name": name}, output_summary={"found": False}, evidence_refs=[])
        return _ok(tool, {"found": False, "name": name}, warnings=["not_found"])
    except Exception as e:
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="error", input_summary={"name": name}, output_summary={"error": type(e).__name__}, evidence_refs=[])
        return _err(tool, str(e))


def primitive_minimax_h3_build_prompt(
    *,
    task: str = "t2va",
    scene: str,
    duration_seconds: int = 10,
    aspect: str = "16:9",
    language: str = "English",
    visual_notes: str = "",
    audio_notes: str = "",
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.minimax_h3_build_prompt"
    try:
        from aml_engine.services.minimax_h3 import build_fl2va_prompt, build_i2va_prompt, build_t2va_prompt

        if task == "i2va":
            prompt = build_i2va_prompt(scene=scene, duration_seconds=duration_seconds, language=language)
        elif task == "fl2va":
            prompt = build_fl2va_prompt(scene=scene, duration_seconds=duration_seconds, language=language)
        else:
            prompt = build_t2va_prompt(scene=scene, duration_seconds=duration_seconds, aspect=aspect, language=language, visual_notes=visual_notes, audio_notes=audio_notes)
            task = "t2va"
        payload = {"task": task, "prompt": prompt}
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="ok", input_summary={"task": task, "duration_seconds": duration_seconds, "scene_chars": len(scene or "")}, output_summary={"prompt_chars": len(prompt)}, evidence_refs=[])
        return _ok(tool, payload)
    except Exception as e:
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="error", input_summary={"task": task}, output_summary={"error": type(e).__name__}, evidence_refs=[])
        return _err(tool, str(e))


def primitive_minimax_h3_build_request(
    *,
    task: str,
    prompt: str,
    conditions: list[dict[str, Any]] | None = None,
    short_edge: int | None = None,
    aspect_ratio: str = "auto",
    duration_seconds: int = 10,
    seed: int = 0,
    agent_role: str = "mcp_client",
    org_id: str = "default",
    actor: str = "system",
    correlation_id: str | None = None,
) -> PrimitiveResult:
    tool = "primitive.minimax_h3_build_request"
    try:
        from aml_engine.services.minimax_h3 import build_minimax_h3_request

        payload = {"request": build_minimax_h3_request(task=task, prompt=prompt, conditions=conditions or [], short_edge=short_edge, aspect_ratio=aspect_ratio, duration_seconds=duration_seconds, seed=seed)}
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="ok", input_summary={"task": task, "condition_count": len(conditions or []), "duration_seconds": duration_seconds}, output_summary={"has_request": True}, evidence_refs=[])
        return _ok(tool, payload)
    except Exception as e:
        _log(tool_name=tool, agent_role=agent_role, org_id=org_id, actor=actor, correlation_id=correlation_id,
             status="error", input_summary={"task": task}, output_summary={"error": type(e).__name__}, evidence_refs=[])
        return _err(tool, str(e))
