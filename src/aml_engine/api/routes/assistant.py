from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from aml_engine.agents.base import AgentTask
from aml_engine.agents.multi_agent import MultiAgentOrchestrator
from aml_engine.api.schemas.assistant import AssistantAskRequest, AssistantResponse
from aml_engine.core.config import get_config
from aml_engine.database.connection import session_scope
from aml_engine.database.models import CompanyModel, DetectionFindingModel, InvestigationCaseModel, RiskAssessmentModel, TransactionModel
from aml_engine.database.models_advanced import EDDActionModel, IntelligenceEntryModel, STRFilingModel
from aml_engine.harness.guardrails import GuardrailPolicy, enforce_guardrails
from aml_engine.observability.agent_actions import log_agent_action
from aml_engine.rag.pipeline import RAGPipeline
from aml_engine.security.auth import require_role

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


def _snapshot() -> dict[str, Any]:
    with session_scope() as s:
        txns = list(s.query(TransactionModel).all())
        findings = list(s.query(DetectionFindingModel).all())
        cases = list(s.query(InvestigationCaseModel).all())
        companies = list(s.query(CompanyModel).all())
        risks = list(s.query(RiskAssessmentModel).all())
        str_rows = list(s.query(STRFilingModel).all())
        edd_rows = list(s.query(EDDActionModel).all())
        intel = list(s.query(IntelligenceEntryModel).all())
        latest: dict[str, RiskAssessmentModel] = {}
        for r in risks:
            if r.entity_id not in latest or r.id > latest[r.entity_id].id:
                latest[r.entity_id] = r
        high = [r for r in latest.values() if (r.classification or "").upper() == "HIGH"]
        alerts = [f for f in findings if f.status == "REVIEW_REQUIRED" and getattr(f, "triage_status", "NEW") in ("NEW", "ACKNOWLEDGED", "ESCALATED")]
        untriaged = [f for f in alerts if getattr(f, "triage_status", "NEW") == "NEW"]
        return {
            "transactions_total": len(txns),
            "alerts_open": len(alerts),
            "alerts_untriaged": len(untriaged),
            "high_risk_entities": len(high),
            "cases_open": len([c for c in cases if c.status == "OPEN"]),
            "companies_total": len(companies),
            "suspected_gambling_entities": len([c for c in companies if c.suspected_gambling_link]),
            "str_total": len(str_rows),
            "str_filed": len([r for r in str_rows if r.status in ("FILED", "ACKNOWLEDGED", "UNDER_INVESTIGATION", "PROSECUTED", "CLOSED_NO_ACTION")]),
            "edd_pending": len([r for r in edd_rows if r.status == "PENDING"]),
            "intelligence_entries": len(intel),
            "top_high_risk": [
                {"entity_id": r.entity_id, "score": float(r.score), "classification": r.classification}
                for r in sorted(high, key=lambda x: float(x.score), reverse=True)[:5]
            ],
        }


@router.get("/context")
def assistant_context(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    cfg = get_config()
    return {
        "status": "ok",
        "llm_enabled": bool(cfg.llm.enabled),
        "rag_enabled": bool(cfg.rag.enabled),
        "snapshot": _snapshot(),
        "disclaimer": "AI-assisted review support only. Not a legal determination of guilt or wrongdoing.",
    }


@router.post("/ask", response_model=AssistantResponse)
def assistant_ask(body: AssistantAskRequest, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    cfg = get_config()
    question = body.question.strip()
    snapshot = _snapshot()
    response: dict[str, Any] = {
        "question": question,
        "answer": "",
        "evidence": [],
        "sources": [],
        "agent_plan": [],
        "warnings": [],
        "disclaimer": "AI-assisted review support only. Human review required. Not a legal determination of guilt or wrongdoing.",
    }

    # Grounded quick facts for common operational questions.
    q = question.lower()
    facts: list[str] = []
    if any(k in q for k in ["highest-risk", "high risk", "highest risk"]):
        top = snapshot.get("top_high_risk") or []
        if top:
            facts.append("Highest-risk entities (latest assessments): " + ", ".join(f"{t['entity_id']} ({t['classification']} {float(t['score']):.2f})" for t in top))
        else:
            facts.append("No HIGH-risk entities are currently recorded.")
    if "alert" in q:
        facts.append(f"Open review-required alerts: {snapshot['alerts_open']} ({snapshot['alerts_untriaged']} untriaged).")
    if "case" in q or "investigation" in q:
        facts.append(f"Open cases: {snapshot['cases_open']}.")
    if "transaction" in q:
        facts.append(f"Transactions monitored: {snapshot['transactions_total']}.")
    if "str" in q or "report" in q:
        facts.append(f"STR filings: {snapshot['str_total']} total, {snapshot['str_filed']} filed/advanced.")
    if "pending" in q or "compliance" in q or "review" in q:
        facts.append(f"Pending compliance actions: {snapshot['alerts_untriaged']} untriaged alerts, {snapshot['edd_pending']} EDD actions awaiting approval.")

    if body.use_rag and body.case_id and cfg.rag.enabled:
        try:
            rag = RAGPipeline()
            rag_result = rag.answer(case_id=body.case_id, question=question, k=5, use_llm=cfg.llm.enabled)
            rag_dict = rag_result.to_dict() if hasattr(rag_result, "to_dict") else rag_result
            response["sources"].append({"type": "rag", "case_id": body.case_id, "citations": rag_dict.get("citations", [])})
            response["evidence"].extend(rag_dict.get("citations", [])[:10])
            facts.append("Case evidence summary: " + str(rag_dict.get("answer", ""))[:1200])
        except Exception as e:
            response["warnings"].append(f"rag_unavailable:{type(e).__name__}")

    if body.use_agents:
        try:
            orch = MultiAgentOrchestrator()
            task = AgentTask(goal=question, case_id=body.case_id, entity_id=body.entity_id, question=question, context={"snapshot": snapshot, "requested_by": user.get("sub")})
            result = orch.run(task)
            result_dict = result.to_dict() if hasattr(result, "to_dict") else {}
            response["agent_plan"] = result_dict.get("plan", [])
            for r in result_dict.get("results", []):
                if r.get("summary"):
                    facts.append(f"[{r.get('agent','agent')}] {str(r.get('summary'))[:700]}")
                for ev in (r.get("evidence") or [])[:5]:
                    response["evidence"].append(ev)
            response["warnings"].extend(result_dict.get("warnings", []))
            response["sources"].append({"type": "agents", "plan": response["agent_plan"]})
        except Exception as e:
            response["warnings"].append(f"agents_unavailable:{type(e).__name__}")

    if not facts:
        facts.append(
            "I can answer using current AML platform data (alerts, cases, entities, transactions, STR/EDD status) and case evidence when a case ID is provided. "
            f"Current snapshot: {snapshot['alerts_open']} open alerts, {snapshot['high_risk_entities']} high-risk entities, {snapshot['cases_open']} open cases, {snapshot['transactions_total']} transactions monitored."
        )

    # Dedupe while preserving order.
    seen = set()
    ordered = []
    for f in facts:
        key = f.strip()
        if key and key not in seen:
            seen.add(key)
            ordered.append(key)
    response["answer"] = "\n\n".join(ordered[:8])
    response["snapshot"] = snapshot
    response["llm_enabled"] = bool(cfg.llm.enabled)

    # Guardrail pass on final composed answer.
    from aml_engine.agents.base import AgentResult
    gr = enforce_guardrails(AgentResult(agent="assistant_api", ok=True, summary=response["answer"], data={"sources": response["sources"]}), GuardrailPolicy())
    if not gr.ok:
        response["answer"] = gr.summary
        response["warnings"].extend(gr.warnings)
    response["disclaimer"] = gr.disclaimer

    log_agent_action(
        agent_role="assistant_api",
        tool_name="api.assistant.ask",
        status="ok" if gr.ok else "blocked",
        input_summary={"question": question[:500], "case_id": body.case_id, "entity_id": body.entity_id, "use_rag": body.use_rag, "use_agents": body.use_agents},
        output_summary={"plan": response.get("agent_plan", []), "warning_count": len(response.get("warnings", []))},
        evidence_refs={"refs": response.get("evidence", [])[:20]},
        actor=str(user.get("sub") or user.get("username") or "api_user"),
        strict=False,
    )
    return response
