"""Orchestration role cards and plans (blueprint + runtime metadata)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AgentRoleCard:
    name: str
    mission: str
    allowed_tools: tuple[str, ...] = ()
    denied_tools: tuple[str, ...] = ()
    outputs: tuple[str, ...] = ()
    requires_human_review: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "mission": self.mission,
            "allowed_tools": list(self.allowed_tools),
            "denied_tools": list(self.denied_tools),
            "outputs": list(self.outputs),
            "requires_human_review": self.requires_human_review,
        }


@dataclass(frozen=True)
class OrchestrationPlan:
    name: str
    objective: str
    steps: tuple[str, ...]
    role_cards: tuple[AgentRoleCard, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "objective": self.objective,
            "steps": list(self.steps),
            "role_cards": [r.to_dict() for r in self.role_cards],
        }


DEFAULT_ROLE_CARDS: tuple[AgentRoleCard, ...] = (
    AgentRoleCard(
        name="triage_agent",
        mission="Prioritize alerts/entities using risk, findings, and case context.",
        allowed_tools=("list_alerts", "get_alert", "entity_risk", "list_cases", "transaction_for_account", "graph_status"),
        outputs=("priority", "recommended_next_step", "evidence_refs"),
    ),
    AgentRoleCard(
        name="graph_agent",
        mission="Explain network relationships and evidence subgraphs for an entity/case.",
        allowed_tools=("graph_status", "graph_evidence_subgraph", "entity_risk", "transaction_for_account", "get_case"),
        outputs=("network_summary", "paths", "evidence_subgraph"),
    ),
    AgentRoleCard(
        name="rag_agent",
        mission="Retrieve case evidence and answer analyst questions with citations.",
        allowed_tools=("search_evidence", "get_case", "list_cases", "rag_query", "list_skills"),
        outputs=("answer", "citations", "gaps"),
    ),
    AgentRoleCard(
        name="investigation_agent",
        mission="Synthesize entity/case evidence into an investigation summary.",
        allowed_tools=("list_alerts", "get_alert", "entity_risk", "search_evidence", "list_cases", "get_case", "transaction_for_account", "graph_evidence_subgraph", "rag_query"),
        outputs=("investigation_summary", "timeline", "recommended_actions"),
    ),
    AgentRoleCard(
        name="report_agent",
        mission="Draft regulator-facing SAR/STR narrative support for human review.",
        allowed_tools=("entity_risk", "search_evidence", "get_case", "list_alerts", "get_alert", "transaction_for_account", "rag_query"),
        outputs=("draft_narrative", "citations", "human_review_required"),
        requires_human_review=True,
    ),
)


def build_default_plan(*, goal: str, case_id: str | None = None, entity_id: str | None = None) -> OrchestrationPlan:
    g = (goal or "").lower()
    if "report" in g or "str" in g or "sar" in g:
        steps = ("investigation_agent", "rag_agent", "report_agent")
    elif "graph" in g or "network" in g:
        steps = ("graph_agent",)
    elif case_id and entity_id:
        steps = ("triage_agent", "graph_agent", "rag_agent", "investigation_agent")
    elif entity_id:
        steps = ("triage_agent", "graph_agent", "investigation_agent")
    else:
        steps = ("triage_agent",)
    cards = tuple(r for r in DEFAULT_ROLE_CARDS if r.name in set(steps))
    return OrchestrationPlan(name="default_aml_plan", objective=goal, steps=steps, role_cards=cards)
