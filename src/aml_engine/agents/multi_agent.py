from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from aml_engine.agents.base import AgentResult, AgentTask
from aml_engine.agents.registry import AgentRegistry, default_registry
from aml_engine.harness.guardrails import GuardrailPolicy, enforce_guardrails
from aml_engine.mcp_server.toolsets import get_agent_tool_scope
from aml_engine.observability.agent_actions import log_agent_action


@dataclass
class OrchestrationResult:
    ok: bool
    plan: list[str]
    results: list[AgentResult] = field(default_factory=list)
    summary: str = ""
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "plan": self.plan,
            "results": [r.to_dict() for r in self.results],
            "summary": self.summary,
            "warnings": self.warnings,
            "disclaimer": "Review-support output only; not a legal determination of guilt.",
        }


class MultiAgentOrchestrator:
    """Simple supervisor-mediated sequential orchestrator.

    It is intentionally deterministic and auditable (no autonomous external actions).
    """

    def __init__(self, registry: AgentRegistry | None = None, policy: GuardrailPolicy | None = None):
        self.registry = registry or default_registry()
        self.policy = policy or GuardrailPolicy()

    def plan(self, task: AgentTask) -> list[str]:
        """Deterministic, rule-based plan selection (no LLM planner).

        The action space is bounded to registered agent names; callers may further
        enforce per-agent RBAC before execution.
        """
        goal = (task.goal or "").lower()
        if task.question and task.case_id:
            plan = ["rag_agent", "investigation_agent"] if task.entity_id else ["rag_agent"]
        elif "triage" in goal or task.alert_id is not None:
            plan = ["triage_agent", "graph_agent", "investigation_agent"]
        elif "report" in goal or "str" in goal or "sar" in goal:
            plan = ["investigation_agent", "rag_agent", "report_agent"] if task.case_id else ["investigation_agent", "report_agent"]
        elif "graph" in goal or "network" in goal:
            plan = ["graph_agent"]
        elif task.case_id and task.entity_id:
            plan = ["triage_agent", "graph_agent", "rag_agent", "investigation_agent"]
        elif task.entity_id:
            plan = ["triage_agent", "graph_agent", "investigation_agent"]
        else:
            plan = ["triage_agent"]
        # Bound to registered agents only.
        allowed = {a["name"] for a in self.registry.list()}
        return [p for p in plan if p in allowed]

    def run(self, task: AgentTask) -> OrchestrationResult:
        plan = self.plan(task)[: self.policy.max_steps]
        results: list[AgentResult] = []
        warnings: list[str] = []
        for name in plan:
            scope = get_agent_tool_scope(name)
            agent = self.registry.get(name)
            result = agent.run(task)
            result = enforce_guardrails(result, self.policy)
            results.append(result)
            log_agent_action(
                agent_role=name,
                tool_name=f"agent.{name}.run",
                status="ok" if result.ok else "error",
                input_summary={
                    "goal": task.goal,
                    "case_id": task.case_id,
                    "entity_id": task.entity_id,
                    "mcp_tool_scope": list(scope.allowed_tools),
                },
                output_summary={"ok": result.ok, "summary": result.summary[:300]},
                evidence_refs={"refs": result.evidence[:20]},
                actor="orchestrator",
                strict=False,
            )
            warnings.extend(result.warnings)
            # feed lightweight context forward
            task.context[f"{name}_result"] = result.data
        ok = all(r.ok for r in results) if results else False
        summary = " | ".join(r.summary[:180] for r in results[:3]) if results else "No agents executed."
        return OrchestrationResult(ok=ok, plan=plan, results=results, summary=summary, warnings=sorted(set(warnings)))
