from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from aml_engine.agents.base import AgentTask
from aml_engine.agents.multi_agent import MultiAgentOrchestrator
from aml_engine.agents.registry import default_registry
from aml_engine.core.config import get_config
from aml_engine.harness.guardrails import enforce_guardrails
from aml_engine.intelligence.llm_gateway import LLMGateway, LLMGatewayConfig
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
    model: str | None = None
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


def _log_run(*, agent_name: str, user: dict, task: AgentTask, status: str, summary: str, evidence: list[dict] | None = None, model: str | None = None) -> None:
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
            "model": model,
        },
        output_summary={"summary": summary[:500], "model": model},
        evidence_refs={"refs": (evidence or [])[:20]},
        actor=str(user.get("sub") or user.get("username") or "api_user"),
        strict=False,
    )


def _llm_gateway() -> LLMGateway:
    llm = get_config().llm
    return LLMGateway(
        LLMGatewayConfig(
            enabled=bool(llm.enabled),
            provider=llm.provider,
            model=llm.model,
            timeout_seconds=llm.timeout_seconds,
            max_tokens=llm.max_tokens,
            redact_pii=llm.redact_pii,
            block_on_pii=llm.block_on_pii,
            allow_provider_fallback=llm.allow_provider_fallback,
            allowed_providers=getattr(llm, "allowed_providers", None) or ["deterministic", "litellm", "openai", "project_ai_gateway"],
            api_base=getattr(llm, "api_base", "") or "",
            api_key_env=getattr(llm, "api_key_env", "") or "",
            gateway_user=getattr(llm, "gateway_user", "") or "",
            gateway_tags=list(getattr(llm, "gateway_tags", []) or []),
        )
    )


def _available_models() -> list[dict[str, object]]:
    cfg = get_config()
    models: list[dict[str, object]] = []
    seen: set[str] = set()

    def add(model_id: str, *, label: str | None = None, provider: str | None = None, available: bool = True, note: str = "") -> None:
        mid = (model_id or "").strip()
        if not mid or mid in seen:
            return
        seen.add(mid)
        models.append({
            "id": mid,
            "label": label or mid,
            "provider": provider or cfg.llm.provider,
            "available": available,
            "note": note,
        })

    add(
        cfg.llm.model,
        label=f"{cfg.llm.model} (configured)",
        provider=cfg.llm.provider,
        available=bool(cfg.llm.enabled),
        note="Configured in AML LLM settings." if cfg.llm.enabled else "Configured, but LLM calls are currently disabled by runtime config.",
    )
    add("deterministic", label="Deterministic (no external LLM)", provider="deterministic", available=True, note="Safe local summary mode; no external model call.")
    return models


def _maybe_apply_model(*, requested_model: str | None, data: dict) -> dict:
    """If a model is requested, run a guarded LLM summary pass and expose the actual model used/requested."""
    requested = (requested_model or "").strip()
    data["requested_model"] = requested or None
    data["model"] = None
    data["model_execution"] = {
        "requested": requested or None,
        "used": None,
        "provider": None,
        "llm_enabled": bool(get_config().llm.enabled),
        "status": "not_requested",
    }
    if not requested:
        return data

    gateway = _llm_gateway()
    summary = str(data.get("summary") or "")
    plan = data.get("plan") or []
    results = data.get("results") or []
    compact_results = []
    for item in results[:6] if isinstance(results, list) else []:
        if not isinstance(item, dict):
            continue
        compact_results.append({
            "agent": item.get("agent"),
            "ok": item.get("ok"),
            "summary": str(item.get("summary") or "")[:500],
            "warnings": (item.get("warnings") or [])[:5],
        })
    prompt = (
        "You are assisting an AML analyst. Produce a concise factual review summary.\n"
        "Do not make a legal determination of guilt or wrongdoing. Do not instruct anyone to hide information.\n"
        f"Requested model: {requested}\n"
        f"Plan: {plan}\n"
        f"Orchestrator summary: {summary}\n"
        f"Agent outputs: {compact_results}\n"
        "Return: 1) key findings, 2) evidence gaps, 3) next analyst action."
    )
    llm_result = gateway.complete(prompt, model=requested)
    model_meta = {
        "requested": requested,
        "used": llm_result.model,
        "provider": llm_result.provider,
        "llm_enabled": bool(get_config().llm.enabled),
        "status": "ok" if llm_result.ok else "error",
        "warnings": llm_result.warnings,
        "redacted": llm_result.redacted,
    }
    data["model"] = llm_result.model
    data["model_execution"] = model_meta
    if llm_result.ok and llm_result.content:
        data["model_summary"] = llm_result.content
        data["summary"] = (
            str(data.get("summary") or "").strip()
            + "\n\nModel-assisted summary (" + str(llm_result.model) + ", " + str(llm_result.provider) + "): \n"
            + str(llm_result.content).strip()
        ).strip()
    else:
        existing = list(data.get("warnings") or [])
        existing.append("model_execution_failed:" + ",".join(llm_result.warnings or ["unknown"]))
        data["warnings"] = sorted(set(existing))
        data["model_summary"] = llm_result.content
    return data


@router.get("")
def list_agents(user: dict = Depends(require_user)):
    agents = []
    for a in default_registry().list():
        agents.append({**a, "allowed_roles": list(AGENT_ROLE_SCOPES.get(a["name"], ("admin",)))})
    return {"agents": agents}


@router.get("/capabilities")
def capabilities(user: dict = Depends(require_user)):
    from aml_engine.core.config import config_status
    cfg = get_config()
    return {
        "config": config_status(),
        "mcp_tool_scopes": describe_tool_scopes(),
        "rbac_agent_scopes": {k: list(v) for k, v in AGENT_ROLE_SCOPES.items()},
        "models": _available_models(),
        "llm": {
            "enabled": bool(cfg.llm.enabled),
            "provider": cfg.llm.provider,
            "default_model": cfg.llm.model,
        },
    }


@router.get("/models")
def list_models(user: dict = Depends(require_user)):
    cfg = get_config()
    return {
        "models": _available_models(),
        "default_model": cfg.llm.model,
        "llm_enabled": bool(cfg.llm.enabled),
        "provider": cfg.llm.provider,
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
    ctx = dict(body.context or {})
    requested_model = (body.model or "").strip() or None
    if requested_model:
        ctx["model_id"] = requested_model
        ctx["requested_model"] = requested_model
    task = AgentTask(
        goal=body.goal,
        case_id=body.case_id,
        entity_id=body.entity_id,
        alert_id=body.alert_id,
        question=body.question,
        context=ctx,
    )
    plan = orch.plan(task)
    for name in plan:
        _enforce_agent_scope(user, name)
    result = orch.run(task)
    data = result.to_dict()
    data = _maybe_apply_model(requested_model=requested_model, data=data)
    _log_run(
        agent_name="orchestrator",
        user=user,
        task=task,
        status="ok" if result.ok else "error",
        summary=str(data.get("summary") or result.summary),
        evidence=[{"agent": r.agent, "ok": r.ok} for r in result.results],
        model=requested_model,
    )
    return data


@router.post("/run/{agent_name}")
def run_single_agent(agent_name: str, body: AgentRunIn, user: dict = Depends(require_user)):
    reg = default_registry()
    try:
        agent = reg.get(agent_name)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"unknown agent: {agent_name}")
    _enforce_agent_scope(user, agent_name)
    ctx = dict(body.context or {})
    requested_model = (body.model or "").strip() or None
    if requested_model:
        ctx["model_id"] = requested_model
        ctx["requested_model"] = requested_model
    task = AgentTask(
        goal=body.goal,
        case_id=body.case_id,
        entity_id=body.entity_id,
        alert_id=body.alert_id,
        question=body.question,
        context=ctx,
    )
    result = agent.run(task)
    result = enforce_guardrails(result)
    res = result.to_dict()
    if requested_model:
        res = _maybe_apply_model(requested_model=requested_model, data=res)
    else:
        res["requested_model"] = None
        res["model"] = None
    _log_run(
        agent_name=agent_name,
        user=user,
        task=task,
        status="ok" if res.get("ok") else "error",
        summary=str(res.get("summary") or ""),
        evidence=res.get("evidence") if isinstance(res.get("evidence"), list) else [],
        model=requested_model,
    )
    return res
