from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select

from aml_engine.core.config import get_config
from aml_engine.database.connection import session_scope
from aml_engine.database.models_advanced import IntelligenceEntryModel
from aml_engine.intelligence.feeds import ingest_industry_list, ingest_regulator_bulletin
from aml_engine.intelligence.llm_gateway import LLMGateway, LLMGatewayConfig
from aml_engine.security.auth import require_role, require_user
from aml_engine.security.pii import PIIScrubber

router = APIRouter(prefix="/api/intelligence", tags=["intelligence"])


class EntryIn(BaseModel):
    entity_id: str
    category: str = "INDUSTRY"
    title: str
    detail: str = ""
    severity: str = "MEDIUM"
    external_ref: str | None = None


class PIIScanIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=20000)
    redact: bool = True


class LLMCompleteIn(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=20000)
    system: str | None = None
    model: str | None = None
    redact_pii: bool | None = None
    block_on_pii: bool | None = None


def _gateway_from_config(*, redact_pii: bool | None = None, block_on_pii: bool | None = None) -> LLMGateway:
    cfg = get_config()
    llm = cfg.llm
    gateway_cfg = LLMGatewayConfig(
        enabled=llm.enabled,
        provider=llm.provider,
        model=llm.model,
        timeout_seconds=llm.timeout_seconds,
        max_tokens=llm.max_tokens,
        redact_pii=llm.redact_pii if redact_pii is None else redact_pii,
        block_on_pii=llm.block_on_pii if block_on_pii is None else block_on_pii,
        allow_provider_fallback=llm.allow_provider_fallback,
        allowed_providers=getattr(llm, "allowed_providers", None) or ["deterministic", "litellm", "openai", "project_ai_gateway"],
        api_base=getattr(llm, "api_base", "") or "",
        api_key_env=getattr(llm, "api_key_env", "") or "",
        gateway_user=getattr(llm, "gateway_user", "") or "",
        gateway_tags=list(getattr(llm, "gateway_tags", []) or []),
    )
    return LLMGateway(gateway_cfg)


@router.post("/regulator")
def regulator(body: list[EntryIn], user: dict = Depends(require_user)):
    return ingest_regulator_bulletin([b.model_dump() for b in body])


@router.post("/industry")
def industry(body: list[EntryIn], user: dict = Depends(require_user)):
    return ingest_industry_list([b.model_dump() for b in body])


@router.get("")
def list_entries(limit: int = 200, category: str | None = None, entity_id: str | None = None, user: dict = Depends(require_user)):
    limit = max(1, min(limit, 1000))
    with session_scope() as s:
        stmt = select(IntelligenceEntryModel).order_by(IntelligenceEntryModel.id.desc())
        if category:
            stmt = stmt.where(IntelligenceEntryModel.category == category.upper())
        if entity_id:
            stmt = stmt.where(IntelligenceEntryModel.entity_id == entity_id)
        rows = list(s.scalars(stmt).all())[:limit]
        return [{
            "id": r.id,
            "entity_id": r.entity_id,
            "source": r.source,
            "category": r.category,
            "title": r.title,
            "detail": r.detail,
            "severity": r.severity,
            "external_ref": r.external_ref,
            "received_at": r.received_at.isoformat() if r.received_at else None,
        } for r in rows]


@router.get("/{entity_id}")
def for_entity(entity_id: str, user: dict = Depends(require_user)):
    with session_scope() as s:
        rows = list(s.scalars(select(IntelligenceEntryModel)
                              .where(IntelligenceEntryModel.entity_id == entity_id)))
        return [{"source": r.source, "category": r.category, "title": r.title,
                 "severity": r.severity, "received_at": r.received_at.isoformat() if r.received_at else None}
                for r in rows]


@router.get("/config/status")
def config_status(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    cfg = get_config()
    try:
        from aml_engine.core.config import config_status as _config_status

        snap = _config_status()
    except Exception:
        snap = {}
    graph_snap = snap.get("graph", {})
    agentic_snap = snap.get("agentic", {})
    minimax_snap = snap.get("minimax_h3", {})
    return {
        "pii": {"enabled": cfg.pii.enabled, "use_presidio": cfg.pii.use_presidio},
        "llm": {
            "enabled": cfg.llm.enabled,
            "provider": cfg.llm.provider,
            "model": cfg.llm.model,
            "redact_pii": cfg.llm.redact_pii,
            "block_on_pii": cfg.llm.block_on_pii,
            "allow_provider_fallback": cfg.llm.allow_provider_fallback,
            "api_base_configured": bool(getattr(cfg.llm, 'api_base', '')),
            "api_key_env": getattr(cfg.llm, 'api_key_env', ''),
        },
        "graph": graph_snap
        if graph_snap
        else {
            "enabled": cfg.graph.enabled,
            "provider": cfg.graph.provider,
            "evidence_max_hops": cfg.graph.evidence_max_hops,
            "evidence_max_nodes": cfg.graph.evidence_max_nodes,
            "evidence_max_edges": cfg.graph.evidence_max_edges,
        },
        "agentic": agentic_snap
        if agentic_snap
        else {
            "primitives_enabled": cfg.agentic.primitives_enabled,
            "orchestration_enabled": cfg.agentic.orchestration_enabled,
            "require_action_log": cfg.agentic.require_action_log,
            "max_tool_steps_per_task": cfg.agentic.max_tool_steps_per_task,
        },
        "minimax_h3": minimax_snap
        if minimax_snap
        else {
            "enabled": cfg.minimax_h3.enabled,
            "repo_path": cfg.minimax_h3.repo_path,
            "api_base_configured": bool(cfg.minimax_h3.api_base_url),
            "sglang_base_configured": bool(cfg.minimax_h3.sglang_base_url),
            "api_key_env": cfg.minimax_h3.api_key_env,
        },
    }


@router.post("/pii/scan")
def pii_scan(body: PIIScanIn, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    cfg = get_config()
    scrubber = PIIScrubber(enabled=cfg.pii.enabled, use_presidio=cfg.pii.use_presidio)
    if body.redact:
        result = scrubber.redact(body.text, placeholder_template=cfg.pii.placeholder_template)
        return {
            "engine": result.engine,
            "redacted": bool(result.findings),
            "findings": result.findings,
            "redacted_text": result.redacted_text,
        }
    findings = scrubber.analyze(body.text)
    return {
        "engine": "presidio" if (cfg.pii.use_presidio and cfg.pii.enabled) else ("regex" if cfg.pii.enabled else "disabled"),
        "redacted": False,
        "findings": [
            {"entity_type": f.entity_type, "start": f.start, "end": f.end, "score": f.score}
            for f in findings
        ],
        "redacted_text": body.text,
    }


@router.post("/llm/complete")
def llm_complete(body: LLMCompleteIn, user: dict = Depends(require_role("admin", "compliance_officer"))):
    """Controlled LLM completion endpoint (PII-redacted by default)."""
    cfg = get_config()
    gateway = _gateway_from_config(redact_pii=body.redact_pii, block_on_pii=body.block_on_pii)
    result = gateway.complete(body.prompt, system=body.system or cfg.llm.system_prompt, model=body.model)
    return {
        "ok": result.ok,
        "provider": result.provider,
        "model": result.model,
        "content": result.content,
        "redacted": result.redacted,
        "pii_findings": result.pii_findings,
        "warnings": result.warnings,
        "usage": result.usage,
    }
