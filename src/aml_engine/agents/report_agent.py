from __future__ import annotations

from aml_engine.agentic.services import primitive_entity_risk, primitive_search_evidence, primitive_transaction_for_account
from aml_engine.agents.base import AgentResult, AgentTask
from aml_engine.observability.agent_actions import log_agent_action


class SARReportAgent:
    name: str = "report_agent"
    description: str = "Drafts STR/SAR narrative text for human compliance review (draft-only; never files/submits)."

    def run(self, task: AgentTask) -> AgentResult:
        entity_id = task.entity_id or task.context.get("entity_id")
        case_id = task.case_id or task.context.get("case_id")
        actor = str(task.context.get("actor") or self.name)
        if not entity_id:
            return AgentResult(self.name, False, "Missing entity_id for SAR draft.", warnings=["missing_entity_id"])

        risk = primitive_entity_risk(entity_id, agent_role="compliance_officer", actor=actor)
        txns = primitive_transaction_for_account(entity_id, limit=25, agent_role="compliance_officer", actor=actor)
        evidence_hits = []
        if case_id:
            ev = primitive_search_evidence(
                case_id,
                f"suspicious activity indicators for {entity_id}",
                top_k=3,
                agent_role="compliance_officer",
                actor=actor,
            )
            evidence_hits = (ev.payload or {}).get("hits") or []

        tx_list = (txns.payload or {}).get("transactions") or []
        total = sum(float(t.get("amount", 0) or 0) for t in tx_list)
        classification = (risk.payload or {}).get("classification")
        score = (risk.payload or {}).get("score")

        # Draft-only language. No guilt assertions. No filing/submission action.
        narrative = (
            "DRAFT STR/SAR NARRATIVE — HUMAN REVIEW REQUIRED (NOT A FILING)\n"
            f"Subject entity: {entity_id}. Risk classification: {classification} (score={score}). "
            f"Observed {len(tx_list)} recent related transactions totaling {total:.2f} in reviewed records. "
            "Rule-based AML controls generated review-required indicators; this draft summarizes those indicators for compliance officer review. "
            "Reason for review: transaction/rule indicators may be consistent with typologies indicated by the triggered rules, based on available evidence. "
            "This draft does not determine guilt or wrongdoing and must not be treated as a regulatory filing or as confirmation that any report was submitted.\n"
            "Required analyst/officer actions before any decision: confirm KYC/CDD, source of funds/source of wealth, beneficial ownership, "
            "supporting documents, and independent case context. Any filing decision remains human-initiated through approved channels."
        )

        citations = [e.__dict__ for e in (risk.evidence + txns.evidence[:5])]
        for h in evidence_hits[:3]:
            citations.append({"kind": "document_chunk", "ref_id": str(h.get("id")), "note": str(h.get("source_name", ""))})

        result = AgentResult(
            agent=self.name,
            ok=risk.ok,
            summary=narrative[:500],
            evidence=citations,
            data={
                "narrative": narrative,
                "classification": classification,
                "score": score,
                "transaction_total": total,
                "draft_only": True,
                "human_review_required": True,
                "auto_submit": False,
            },
            warnings=["draft_only_human_review_required", "no_auto_submission"],
        )

        # Full trace for evidentiary audit (inputs/context refs/output summary). No raw prompts to external LLM here.
        log_agent_action(
            agent_role=self.name,
            tool_name="agent.report_agent.generate_draft",
            status="ok" if result.ok else "error",
            input_summary={
                "entity_id": entity_id,
                "case_id": case_id,
                "goal": task.goal,
                "question": task.question,
                "risk": risk.payload,
                "transaction_count": len(tx_list),
                "transaction_total": total,
                "evidence_hit_ids": [h.get("id") for h in evidence_hits[:10]],
                "context_keys": sorted(list((task.context or {}).keys()))[:30],
            },
            output_summary={
                "draft_only": True,
                "human_review_required": True,
                "auto_submit": False,
                "narrative_preview": narrative[:500],
                "citation_count": len(citations),
                "warnings": result.warnings,
            },
            evidence_refs={"refs": citations[:30]},
            actor=actor,
            strict=False,
        )
        return result
