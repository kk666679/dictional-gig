from __future__ import annotations

from aml_engine.agentic.services import (
    primitive_entity_risk,
    primitive_list_cases,
    primitive_transaction_for_account,
)
from aml_engine.agents.base import AgentResult, AgentTask


class TriageAgent:
    name: str = "triage_agent"
    description: str = "Prioritizes alerts/entities using risk, rule evidence, and case context."

    def run(self, task: AgentTask) -> AgentResult:
        entity_id = task.entity_id or task.context.get("entity_id")
        if not entity_id:
            return AgentResult(self.name, False, "Missing entity_id for triage.", warnings=["missing_entity_id"])
        risk = primitive_entity_risk(entity_id, agent_role="analyst", actor=self.name)
        txns = primitive_transaction_for_account(entity_id, limit=25, agent_role="analyst", actor=self.name)
        cases = primitive_list_cases(agent_role="analyst", actor=self.name)
        related_cases = [c for c in (cases.payload.get("cases") or []) if c.get("entity_id") == entity_id]
        score = (risk.payload or {}).get("score")
        classification = (risk.payload or {}).get("classification", "UNKNOWN")
        txn_count = len((txns.payload or {}).get("transactions") or [])
        priority = "HIGH" if classification == "HIGH" else "MEDIUM" if classification in {"MEDIUM", "LOW"} else "LOW"
        next_step = "escalate_case" if classification in {"HIGH", "MEDIUM"} else "monitor"
        summary = (
            f"Triage for {entity_id}: classification={classification}, score={score}, "
            f"related_cases={len(related_cases)}, recent_txns={txn_count}. Recommended next step: {next_step}."
        )
        evidence = []
        evidence.extend(risk.evidence)
        evidence.extend(txns.evidence[:10])
        return AgentResult(
            agent=self.name,
            ok=risk.ok,
            summary=summary,
            evidence=[e.__dict__ for e in evidence],
            data={
                "entity_id": entity_id,
                "priority": priority,
                "classification": classification,
                "score": score,
                "related_case_count": len(related_cases),
                "transaction_count": txn_count,
                "recommended_next_step": next_step,
            },
            warnings=([] if risk.ok else ["risk_lookup_failed"]),
        )
