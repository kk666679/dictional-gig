from __future__ import annotations

from aml_engine.agentic.services import primitive_entity_risk, primitive_transaction_for_account
from aml_engine.agents.base import AgentResult, AgentTask


class InvestigationAgent:
    name: str = "investigation_agent"
    description: str = "Builds an evidence-backed investigation summary for analyst review."

    def run(self, task: AgentTask) -> AgentResult:
        entity_id = task.entity_id or task.context.get("entity_id")
        if not entity_id:
            return AgentResult(self.name, False, "Missing entity_id for investigation summary.", warnings=["missing_entity_id"])
        risk = primitive_entity_risk(entity_id, agent_role="analyst", actor=self.name)
        txns = primitive_transaction_for_account(entity_id, limit=50, agent_role="analyst", actor=self.name)
        transactions = (txns.payload or {}).get("transactions") or []
        total = sum(float(t.get("amount", 0) or 0) for t in transactions)
        top = transactions[:5]
        summary = (
            f"Investigation summary for {entity_id}: classification={(risk.payload or {}).get('classification')}, "
            f"score={(risk.payload or {}).get('score')}, txns={len(transactions)}, total_amount={total:.2f}. "
            "Review required before any regulatory or customer action."
        )
        evidence = [e.__dict__ for e in (risk.evidence + txns.evidence[:10])]
        return AgentResult(
            agent=self.name,
            ok=risk.ok and txns.ok,
            summary=summary,
            evidence=evidence,
            data={
                "entity_id": entity_id,
                "risk": risk.payload,
                "transaction_count": len(transactions),
                "transaction_total_amount": total,
                "recent_transactions": top,
            },
            warnings=[*(risk.warnings or []), *(txns.warnings or [])],
        )
