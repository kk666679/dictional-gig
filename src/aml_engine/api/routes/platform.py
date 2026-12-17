from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select

from aml_engine.analysis.entity_resolution import EntityResolver
from aml_engine.analysis.transaction_flow import TransactionFlowAnalyzer
from aml_engine.cache.redis_cache import RedisCache
from aml_engine.core.config import config_status, get_config, resolve_project_path, validate_runtime_security
from aml_engine.database.connection import session_scope
from aml_engine.database.models import AuditLogModel, CompanyModel, DetectionFindingModel, InvestigationCaseModel, RiskAssessmentModel, TransactionModel
from aml_engine.database.repositories import AuditRepository, CaseRepository, FindingRepository, TransactionRepository
from aml_engine.investigation.case_manager import CaseManager
from aml_engine.detection.canonical import DEFAULT_RULE_ORDER, RULE_EVALUATORS
from aml_engine.detection.engine import DetectionEngine
from aml_engine.entities.company import Company
from aml_engine.entities.transaction import Transaction
from aml_engine.harness.guardrails import GuardrailPolicy, check_guilt_assertions, check_prompt_injection, check_screening_leakage, check_tipping_off
from aml_engine.ingestion.ecommerce_loader import EcommerceLoader
from aml_engine.ingestion.ewallet_loader import EWalletLoader
from aml_engine.integrations.s3 import S3EvidenceStore
from aml_engine.notifications.webhook import notify_high
from aml_engine.observability.agent_actions import log_agent_action
from aml_engine.orchestration.roles import DEFAULT_ROLE_CARDS, build_default_plan
from aml_engine.retrieval.embedder import get_embedder
from aml_engine.risk.combination import detect_combinations
from aml_engine.risk.scoring import AMLRiskScorer
from aml_engine.security.auth import require_role, require_user
from aml_engine.validation.validator import validate_and_build
from aml_engine.workers.celery_app import celery_app

router = APIRouter(prefix="/api/platform", tags=["platform"])


class ValidationIn(BaseModel):
    records: list[dict[str, Any]] = Field(default_factory=list)


class IngestParseIn(BaseModel):
    source_type: str = Field("ewallet", pattern="^(ewallet|ecommerce)$")
    path: str = Field(..., min_length=1, description="Workspace-relative or absolute path to CSV/JSON")


class GuardrailCheckIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=20000)
    audience: str = Field("internal", pattern="^(internal|customer|regulator)$")


class DetectionEvalIn(BaseModel):
    transaction: dict[str, Any]
    entity_id: str | None = None


class RiskScoreIn(BaseModel):
    entity_id: str = "ENTITY-DEMO"
    findings: list[dict[str, Any]] = Field(default_factory=list)


class EmbedIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=8000)


class CacheSetIn(BaseModel):
    key: str = Field(..., min_length=1, max_length=200)
    value: Any
    ttl_seconds: int = Field(60, ge=1, le=3600)


class NotifyTestIn(BaseModel):
    entity_id: str = "ENTITY-DEMO"
    score: float = 0.99
    rule_hits: list[str] = Field(default_factory=lambda: ["AML-001"])
    send: bool = False


def _repo_counts() -> dict[str, int]:
    # Uses ORM models directly for exact counts; repositories are also exposed via endpoints.
    with session_scope() as s:
        return {
            "companies": s.query(CompanyModel).count(),
            "transactions": s.query(TransactionModel).count(),
            "findings": s.query(DetectionFindingModel).count(),
            "risk_assessments": s.query(RiskAssessmentModel).count(),
            "cases": s.query(InvestigationCaseModel).count(),
            "audit_logs": s.query(AuditLogModel).count(),
        }


@router.get("/status")
def platform_status(user: dict = Depends(require_user)):
    cfg = get_config()
    issues = validate_runtime_security(cfg)
    counts = _repo_counts()
    cache = RedisCache()
    embedder = get_embedder()
    return {
        "status": "ok",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "config": config_status(),
        "security_issues": issues,
        "database": {"url": cfg.app.database_url, "counts": counts, "migrations": "alembic versions 0001-0006 present; use db_setup for status/upgrade"},
        "cache": {"backend": "redis", "url_configured": bool(cfg.workers.redis_url), "reachable": cache.ping()},
        "workers": {"mode": "celery" if celery_app is not None else "sync_fallback", "broker_configured": bool(cfg.workers.redis_url)},
        "integrations": {"s3": {"enabled": cfg.storage.s3_enabled, "bucket": cfg.storage.s3_bucket, "region": cfg.storage.s3_region, "endpoint_configured": bool(cfg.storage.s3_endpoint_url or cfg.storage.endpoint_url)}},
        "notifications": {"webhook_configured": bool(cfg.notifications.webhook_url), "slack_configured": bool(cfg.notifications.slack_webhook_url), "teams_configured": bool(cfg.notifications.teams_webhook_url)},
        "observability": {"metrics_endpoint": "/metrics", "agent_action_log_table": "agent_action_logs"},
        "modules": {
            "core": ["config", "logging", "exceptions"],
            "database": ["connection", "init", "models", "repositories", "vector_models"],
            "entities": ["company", "transaction"],
            "validation": ["schema", "validator"],
            "ingestion": ["base", "documents", "ewallet_loader", "ecommerce_loader"],
            "analysis": ["entity_resolution", "transaction_flow", "mule_analysis", "structuring_analysis", "layering_analysis"],
            "detection": ["engine", "canonical", "base_rule", "merchant_mismatch", "gambling_indicators", "ownership_link", "purpose_consistency", "unusual_activity", "documentation_completeness"],
            "risk": ["scoring", "classification", "combination"],
            "graph": ["models", "repository", "factory", "evidence", "validation", "resolution"],
            "reporting": ["str_generator"],
            "investigation": ["case_manager"],
            "retrieval": ["embedder", "service"],
            "rag": ["pipeline", "chunking", "reranker", "context"],
            "intelligence": ["llm_gateway", "feeds"],
            "agentic": ["primitives", "services", "policy", "enforcement"],
            "agents": ["triage", "graph", "rag", "investigation", "report", "multi_agent", "registry"],
            "orchestration": ["roles", "plan"],
            "harness": ["guardrails"],
            "services": ["minimax_h3"],
            "security": ["auth", "pii", "models"],
            "cache": ["redis_cache"],
            "workers": ["celery_app", "tasks"],
            "integrations": ["s3"],
            "notifications": ["webhook"],
            "observability": ["metrics", "agent_actions"],
            "mcp_server": ["server", "toolsets", "audit", "guardrails", "settings", "modules"],
            "api": ["main", "routes/*"],
        },
        "retrieval": {"embedder": type(embedder).__name__, "dim": getattr(embedder, "dim", None)},
    }


@router.get("/database")
def database_status(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    cfg = get_config()
    counts = _repo_counts()
    with session_scope() as s:
        # sqlite version check
        dialect = s.bind.dialect.name if s.bind is not None else "unknown"
    return {
        "database_url": cfg.app.database_url,
        "async_database_url_configured": bool(cfg.app.async_database_url),
        "dialect": dialect,
        "counts": counts,
        "alembic_config": "alembic.ini",
        "migration_versions": ["0001_initial", "0002_alert_triage", "0003_aml_advanced", "0004_pgai_vector", "0005_agent_actions", "0006_evaluation_runs"],
    }


@router.get("/cache/status")
def cache_status(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    cache = RedisCache()
    return {"configured_url": cache.url, "prefix": cache.prefix, "reachable": cache.ping()}


@router.post("/cache/set")
def cache_set(body: CacheSetIn, user: dict = Depends(require_role("admin", "compliance_officer"))):
    cache = RedisCache()
    ok = cache.set_json(body.key, body.value, ttl_seconds=body.ttl_seconds)
    return {"ok": ok, "key": body.key, "ttl_seconds": body.ttl_seconds, "backend_reachable": cache.ping()}


@router.get("/cache/get")
def cache_get(key: str = Query(..., min_length=1), user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    cache = RedisCache()
    return {"key": key, "value": cache.get_json(key), "backend_reachable": cache.ping()}


@router.post("/notifications/test")
def notifications_test(body: NotifyTestIn, user: dict = Depends(require_role("admin", "compliance_officer"))):
    cfg = get_config().notifications
    payload = {"entity_id": body.entity_id, "score": body.score, "classification": "HIGH", "rule_hits": body.rule_hits}
    sent = False
    if body.send:
        notify_high(body.entity_id, body.score, body.rule_hits)
        sent = True
    return {
        "configured": {"webhook": bool(cfg.webhook_url), "slack": bool(cfg.slack_webhook_url), "teams": bool(cfg.teams_webhook_url)},
        "payload": payload,
        "sent": sent,
        "note": "Set send=true to dispatch to configured channels. Delivery is best-effort and never blocks compliance decisions.",
    }


@router.get("/integrations/s3/status")
def s3_status(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    store = S3EvidenceStore()
    cfg = get_config().storage
    import importlib.util
    return {"enabled": store.enabled, "bucket": store.bucket, "region": store.region, "endpoint_url": cfg.s3_endpoint_url or cfg.endpoint_url, "client_available": importlib.util.find_spec('aioboto3') is not None}


@router.post("/validation/transactions")
def validate_transactions(body: ValidationIn, user: dict = Depends(require_user)):
    try:
        txns = validate_and_build(body.records)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {
        "valid": True,
        "count": len(txns),
        "transactions": [
            {
                "transaction_id": t.transaction_id,
                "source_account": t.source_account,
                "destination_account": t.destination_account,
                "amount": str(t.amount),
                "currency": t.currency,
                "transaction_time": t.transaction_time.isoformat(),
            }
            for t in txns
        ],
    }


@router.post("/ingestion/parse")
def ingestion_parse(body: IngestParseIn, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    path = resolve_project_path(body.path)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"source not found: {path}")
    loader = EWalletLoader() if body.source_type == "ewallet" else EcommerceLoader()
    rows = loader.load(path)
    return {"source_type": body.source_type, "path": str(path), "count": len(rows), "sample": rows[:5]}


@router.get("/orchestration/roles")
def orchestration_roles(user: dict = Depends(require_user)):
    return {
        "role_cards": [r.to_dict() for r in DEFAULT_ROLE_CARDS],
        "default_plan_example": build_default_plan(goal="Investigate high-risk entity", entity_id="C-001", case_id="CASE-001").to_dict(),
    }


@router.post("/harness/guardrails/check")
def guardrails_check(body: GuardrailCheckIn, user: dict = Depends(require_user)):
    policy = GuardrailPolicy(audience=body.audience)
    hits = {
        "tipping_off": check_tipping_off(body.text),
        "guilt_assertions": check_guilt_assertions(body.text),
        "screening_leakage": check_screening_leakage(body.text),
        "prompt_injection": check_prompt_injection(body.text),
    }
    blocked = []
    if policy.block_tipping_off and hits["tipping_off"]:
        blocked.append("tipping_off")
    if policy.block_guilt_assertions and hits["guilt_assertions"]:
        blocked.append("guilt_assertions")
    if policy.block_screening_leakage and hits["screening_leakage"]:
        blocked.append("screening_leakage")
    if policy.block_prompt_injection and hits["prompt_injection"]:
        blocked.append("prompt_injection")
    return {"ok": len(blocked) == 0, "blocked_categories": blocked, "hits": hits, "policy": {"audience": policy.audience, "max_steps": policy.max_steps}}


@router.get("/observability/summary")
def observability_summary(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    with session_scope() as s:
        from aml_engine.database.models_agent import AgentActionLogModel
        total = s.query(AgentActionLogModel).count()
        rows = list(s.scalars(select(AgentActionLogModel).order_by(AgentActionLogModel.id.desc()).limit(10)).all())
    return {
        "metrics_endpoint": "/metrics",
        "agent_action_log_count": total,
        "recent_agent_actions": [
            {"id": r.id, "tool_name": r.tool_name, "agent_role": r.agent_role, "status": r.status, "actor": r.actor, "created_at": r.created_at.isoformat() if r.created_at else None}
            for r in rows
        ],
    }


@router.get("/workers/status")
def workers_status(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    cfg = get_config()
    return {
        "celery_available": celery_app is not None,
        "mode": "celery" if celery_app is not None else "sync_fallback",
        "redis_url_configured": bool(cfg.workers.redis_url),
        "tasks": ["aml.run_pipeline", "aml.generate_str"],
    }


@router.get("/analysis/entity-resolution")
def analysis_entity_resolution(entity_id: str | None = None, user: dict = Depends(require_user)):
    with session_scope() as s:
        companies = [
            Company(
                company_id=c.company_id,
                company_name=c.company_name,
                registration_number=c.registration_number,
                business_type=c.business_type,
                owner_id=c.owner_id,
                merchant_id=c.merchant_id,
                account_id=c.account_id,
                risk_status=c.risk_status,
                suspected_gambling_link=c.suspected_gambling_link,
            )
            for c in s.scalars(select(CompanyModel)).all()
        ]
    resolver = EntityResolver(companies)
    result: dict[str, Any] = {"company_count": len(companies)}
    if entity_id:
        linked = resolver.find_shared_ownership(entity_id)
        suspected, owner_id, suspected_related = resolver.has_shared_owner_with_suspected(entity_id)
        result.update({"entity_id": entity_id, "shared_owner_company_ids": linked, "shared_owner_with_suspected": suspected, "owner_id": owner_id, "suspected_related_company_ids": suspected_related})
    else:
        result["sample"] = [
            {"company_id": c.company_id, "shared_owner_company_ids": resolver.find_shared_ownership(c.company_id)}
            for c in companies[:10]
        ]
    return result


@router.get("/analysis/transaction-flow/{account_id}")
def analysis_transaction_flow(account_id: str, user: dict = Depends(require_user)):
    with session_scope() as s:
        rows = list(s.scalars(select(TransactionModel)).all())
    txns = [
        Transaction(
            transaction_id=r.transaction_id, source_account=r.source_account, destination_account=r.destination_account,
            amount=r.amount, currency=r.currency, transaction_time=r.transaction_time, payment_channel=r.payment_channel,
            transaction_reference=r.transaction_reference, merchant_id=r.merchant_id, transaction_purpose=r.transaction_purpose,
        ) for r in rows
    ]
    analyzer = TransactionFlowAnalyzer()
    analyzer.build_graph(txns)
    summary = analyzer.account_summary(account_id)
    return {**summary, "graph_total_volume": analyzer.total_volume(), "graph_edge_count": analyzer.graph.number_of_edges(), "graph_node_count": analyzer.graph.number_of_nodes()}


@router.get("/detection/rules")
def detection_rules(user: dict = Depends(require_user)):
    engine = DetectionEngine()
    return {"default_rule_order": DEFAULT_RULE_ORDER, "enabled_rules": sorted(engine.enabled_rules()), "evaluators": list(RULE_EVALUATORS.keys())}


@router.post("/detection/evaluate")
def detection_evaluate(body: DetectionEvalIn, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    # build transaction using validation
    txns = validate_and_build([body.transaction])
    txn = txns[0]
    with session_scope() as s:
        companies = {c.company_id: c for c in s.scalars(select(CompanyModel)).all()}
    engine = DetectionEngine()
    recent_counts: dict[str, int] = {}
    findings = engine.evaluate_transaction(txn, context={"companies": companies, "recent_counts": recent_counts, "mule_by_account": {}, "struct_by_account": {}, "layer_chains": []})
    triggered = [f for f in findings if f.get("status") == "REVIEW_REQUIRED"]
    log_agent_action(agent_role="platform_api", tool_name="api.platform.detection.evaluate", status="ok", input_summary={"transaction_id": txn.transaction_id, "entity_id": body.entity_id}, output_summary={"triggered": len(triggered)}, actor=str(user.get("sub") or "api"), strict=False)
    return {"transaction_id": txn.transaction_id, "triggered_count": len(triggered), "findings": findings}


@router.post("/risk/score")
def risk_score(body: RiskScoreIn, user: dict = Depends(require_user)):
    cfg = get_config()
    weights = {}
    weights_path = cfg.base_dir / "src" / "configs" / "risk_weights.yaml"
    if not weights_path.exists():
        weights_path = cfg.base_dir / "configs" / "risk_weights.yaml"
    if weights_path.exists():
        import yaml
        data = yaml.safe_load(weights_path.read_text(encoding="utf-8")) or {}
        weights = data.get("weights", data)
    scorer = AMLRiskScorer(weights=weights)
    result = scorer.score(body.entity_id, body.findings)
    combos = detect_combinations({h["rule_id"] for h in result.explanation.get("rule_hits", [])})
    return {
        "entity_id": result.entity_id,
        "score": result.score,
        "classification": result.classification,
        "explanation": result.explanation,
        "combinations": combos,
    }


@router.get("/entities/schemas")
def entities_schemas(user: dict = Depends(require_user)):
    from dataclasses import fields as dc_fields
    from aml_engine.validation.schema import TransactionSchema
    return {
        "company_fields": [f.name for f in dc_fields(Company)],
        "transaction_fields": [f.name for f in dc_fields(Transaction)],
        "transaction_validation_schema": list(TransactionSchema.model_fields.keys()),
    }


@router.post("/retrieval/embed")
def retrieval_embed(body: EmbedIn, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    embedder = get_embedder()
    vector = embedder.embed(body.text)
    return {"provider": type(embedder).__name__, "dim": len(vector), "vector_preview": vector[:8]}


@router.get("/reporting/status")
def reporting_status(user: dict = Depends(require_user)):
    cfg = get_config()
    out = Path(cfg.reporting.output_dir)
    reports = sorted(out.glob("*.json")) if out.exists() else []
    return {"output_dir": str(out), "report_count": len(reports), "reports": [p.name for p in reports[:50]]}


@router.get("/repositories/summary")
def repositories_summary(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    txns = TransactionRepository().list(limit=10)
    review_findings = FindingRepository().list_review_required()
    cases = CaseRepository().list()
    return {
        "transactions_sample": [
            {"transaction_id": t.transaction_id, "amount": float(t.amount), "source_account": t.source_account, "destination_account": t.destination_account}
            for t in txns
        ],
        "review_required_findings": len(review_findings),
        "cases": [{"case_id": c.case_id, "entity_id": c.entity_id, "status": c.status} for c in cases[:20]],
    }


class CaseManagerNoteIn(BaseModel):
    case_id: str
    note: str = Field(..., min_length=1, max_length=2000)


@router.post("/investigation/case-manager/note")
def case_manager_note(body: CaseManagerNoteIn, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    mgr = CaseManager()
    try:
        record = mgr.add_notes(body.case_id, body.note, actor=str(user.get("sub") or "api"))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    AuditRepository().log(action="CASE_MANAGER_NOTE", actor=str(user.get("sub") or "api"), case_id=body.case_id, detail={"via": "platform_api"})
    return {"case_id": record.case_id, "entity_id": record.entity_id, "status": record.status, "notes": record.notes}
