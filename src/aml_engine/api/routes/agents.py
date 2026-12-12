from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from aml_engine.agents.base import AgentTask
from aml_engine.agents.multi_agent import MultiAgentOrchestrator
from aml_engine.agents.registry import default_registry
from aml_engine.harness.guardrails import enforce_guardrails
from aml_engine.mcp_server.toolsets import describe_tool_scopes
from aml_engine.observability.agent_actions import log_agent_action
from aml_engine.security.auth import require_role, require_user

router = APIRouter(prefix="/agents", tags=["agents"])


# Per-agent RBAC scopes. report_agent is restricted (SAR drafting) to compliance/admin.
AGENT_ROLE_SCOPES: dict[str, tuple[str, ...]] = {
    "triage_agent": ("admin", "compliance_officer", "analyst"),
    "graph_agent": ("admin", "compliance_officer", "analyst"),
    "rag_agent": ("admin", "compliance_officer", "analyst"),
    "investigation_agent": ("admin", "compliance_officer", "analyst"),
    "report_agent": ("admin", "compliance_officer"),
}


class AgentRunIn(BaseModel):
    goal: str = Field(..., min_length=1, max_length=4000)
    case_id: str | None = None
    entity_id: str | None = None
    alert_id: int | None = None
    question: str | None = None
    context: dict = Field(default_factory=dict)


def _role_names(user: dict) -> set[str]:
    roles = user.get("roles") or []
    if isinstance(roles, str):
        roles = [r.strip() for r in roles.split(",") if r.strip()]
    return {str(r) for r in roles}


def _enforce_agent_scope(user: dict, agent_name: str) -> None:
    allowed = AGENT_ROLE_SCOPES.get(agent_name, ("admin",))
    if not _role_names(user).intersection(allowed):
        raise HTTPException(status_code=403, detail=f"requires role for {agent_name}: {allowed}")


def _log_run(*, agent_name: str, user: dict, task: AgentTask, status: str, summary: str, evidence: list[dict] | None = None) -> None:
    log_agent_action(
        agent_role=agent_name,
        tool_name=f"api.agents.run.{agent_name}",
        status=status,
        input_summary={
            "goal": task.goal,
            "case_id": task.case_id,
            "entity_id": task.entity_id,
            "alert_id": task.alert_id,
            "question": task.question,
        },
        output_summary={"summary": summary[:500]},
        evidence_refs={"refs": (evidence or [])[:20]},
        actor=str(user.get("sub") or user.get("username") or "api_user"),
        strict=False,
    )


@router.get("")
def list_agents(user: dict = Depends(require_user)):
    agents = []
    for a in default_registry().list():
        agents.append({**a, "allowed_roles": list(AGENT_ROLE_SCOPES.get(a["name"], ("admin",)))})
    return {"agents": agents}


@router.get("/capabilities")
def capabilities(user: dict = Depends(require_user)):
    from aml_engine.core.config import config_status
    return {
        "config": config_status(),
        "mcp_tool_scopes": describe_tool_scopes(),
        "rbac_agent_scopes": {k: list(v) for k, v in AGENT_ROLE_SCOPES.items()},
    }

@router.get("/capabilities")
def capabilities(user: dict = Depends(require_user)):
    from aml_engine.core.config import config_status
    return {
        "config": config_status(),
        "mcp_tool_scopes": describe_tool_scopes(),
        "rbac_agent_scopes": {k: list(v) for k, v in AGENT_ROLE_SCOPES.items()},
    }


@router.get("/skills")
def list_skills(user: dict = Depends(require_user)):
    from pathlib import Path
    root = Path("skills")
    items = []
    if root.exists():
        for p in sorted(root.glob("*/SKILL.md")):
            items.append({"skill": p.parent.name, "path": str(p).replace("\\", "/")})
    return {"skills": items}


@router.post("/run")
def run_agent(body: AgentRunIn, request: Request, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    """Run orchestrated agents. Per-agent RBAC is enforced for each planned agent."""
    orch = MultiAgentOrchestrator()
    task = AgentTask(
        goal=body.goal,
        case_id=body.case_id,
        entity_id=body.entity_id,
        alert_id=body.alert_id,
        question=body.question,
        context=body.context,
    )
    plan = orch.plan(task)
    for name in plan:
        _enforce_agent_scope(user, name)
    result = orch.run(task)
    _log_run(
        agent_name="orchestrator",
        user=user,
        task=task,
        status="ok" if result.ok else "error",
        summary=result.summary,
        evidence=[{"agent": r.agent, "ok": r.ok} for r in result.results],
    )
    return result.to_dict()


@router.post("/run/{agent_name}")
def run_single_agent(agent_name: str, body: AgentRunIn, user: dict = Depends(require_user)):
    reg = default_registry()
    try:
        agent = reg.get(agent_name)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"unknown agent: {agent_name}")
    _enforce_agent_scope(user, agent_name)
    task = AgentTask(
        goal=body.goal,
        case_id=body.case_id,
        entity_id=body.entity_id,
        alert_id=body.alert_id,
        question=body.question,
        context=body.context,
    )
    result = agent.run(task)
    result = enforce_guardrails(result)
    res = result.to_dict()
    _log_run(
        agent_name=agent_name,
        user=user,
        task=task,
        status="ok" if res.get("ok") else "error",
        summary=str(res.get("summary") or ""),
        evidence=res.get("evidence") if isinstance(res.get("evidence"), list) else [],
    )
    return res
