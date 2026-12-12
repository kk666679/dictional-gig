"""Agent workspace page wiring AI SDK-style components to AML endpoints."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx
from nicegui import app, ui

from aml_engine.ui.base import install_shimmer_css
from aml_engine.ui.components import (
    Terminal,
    chain_of_thought,
    confirmation,
    plan,
    prompt_input,
    reasoning,
    sources,
    suggestions,
    tool,
)
from aml_engine.ui.models import (
    ChainOfThoughtModel,
    ChainStep,
    ChainStepStatus,
    PlanModel,
    ReasoningModel,
    SourceModel,
    ToolApproval,
    ToolPart,
    ToolState,
)


def _auth_headers() -> dict[str, str]:
    token = app.storage.user.get("aml_access_token")
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


async def _post_json(path: str, payload: dict[str, Any]) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(f"http://127.0.0.1:8000{path}", json=payload, headers=_auth_headers())
        if r.status_code >= 400:
            raise RuntimeError(f"{r.status_code}: {r.text[:300]}")
        return r.json()


def build_chat_page(*, api_base: str = "") -> None:
    """Register the agent workspace page (mounted under /ui)."""

    @ui.page("/workspace")
    @ui.page("/agent")
    def _page() -> None:
        install_shimmer_css()
        ui.page_title("AML Agent Workspace")

        state: dict[str, Any] = {"busy": False}

        with ui.column().classes("max-w-5xl mx-auto w-full gap-4 p-6"):
            with ui.row().classes("w-full items-center justify-between flex-wrap gap-2"):
                ui.label("AML Agent Workspace").classes("text-xl font-semibold")
                with ui.row().classes("gap-2"):
                    ui.link("Dashboard", "/ui/").classes("text-sm")
                    ui.link("STR review", "/ui/str-review").classes("text-sm")
                    ui.link("Legacy dashboard", "/legacy", new_tab=True).classes("text-sm")
            ui.label("Review-support UI. Outputs require human review; not a legal determination of guilt.").classes("text-xs text-grey-6")

            with ui.row().classes("w-full gap-2 flex-wrap"):
                case_id = ui.input("Case ID (optional)").props("dense outlined").classes("w-64")
                entity_id = ui.input("Entity ID (optional)").props("dense outlined").classes("w-64")

            message_area = ui.column().classes("w-full gap-4")
            trace = Terminal(title="Agent trace")

            async def handle_submit(text: str) -> None:
                if state["busy"]:
                    ui.notify("Request already running", type="warning")
                    return
                state["busy"] = True
                try:
                    with message_area:
                        ui.chat_message(text, name="You", sent=True)
                        plan(PlanModel(
                            title="Triage and investigate",
                            description="Supervisor-selected agent plan",
                            is_streaming=False,
                            steps=["Plan agents", "Run selected tools/agents", "Return evidence-linked summary"],
                        ))
                        reasoning(ReasoningModel(
                            content="Routing request through orchestrated AML agents with guardrails and audit logging.",
                            is_streaming=False,
                        ))
                        chain_of_thought(ChainOfThoughtModel(
                            steps=[
                                ChainStep(label="Validate request scope", status=ChainStepStatus.COMPLETE),
                                ChainStep(label="Execute agent plan", status=ChainStepStatus.ACTIVE),
                                ChainStep(label="Render evidence-linked result", status=ChainStepStatus.PENDING),
                            ],
                            default_open=True,
                        ))

                    payload = {
                        "goal": text,
                        "question": text,
                        "case_id": (case_id.value or "").strip() or None,
                        "entity_id": (entity_id.value or "").strip() or None,
                        "context": {"source": "nicegui-ui"},
                    }
                    trace.write(f"$ POST /agents/run\n{json.dumps(payload, default=str)}\n\n")
                    data = await _post_json("/agents/run", payload)
                    _render_agent_result(message_area, data, trace)
                except Exception as e:
                    with message_area:
                        ui.label(f"Error: {e}").classes("text-sm text-red-7")
                    trace.write(f"[error] {e}\n")
                finally:
                    state["busy"] = False

            prompt_input(on_submit=handle_submit, placeholder="Ask about an alert, case, entity, or SAR draft...")
            suggestions(
                [
                    "Triage highest-risk entities and explain why",
                    "Summarize case evidence for CASE-API-1",
                    "Draft SAR narrative for case CASE-API-1",
                ],
                on_click=lambda s: ui.notify(f"Suggestion selected: {s}", type="info"),
            )


def _render_agent_result(container: ui.column, data: dict[str, Any], trace: Terminal) -> None:
    with container:
        plan_names = data.get("plan") or []
        if plan_names:
            ui.label("Plan: " + " → ".join(plan_names)).classes("text-xs text-grey-7")
        for item in data.get("results") or []:
            tool(ToolPart(
                type=f"tool-{item.get('agent', 'agent')}",
                tool_name=item.get("agent"),
                state=ToolState.OUTPUT_AVAILABLE if item.get("ok") else ToolState.OUTPUT_ERROR,
                input={"agent": item.get("agent")},
                output={
                    "summary": item.get("summary"),
                    "evidence_count": len(item.get("evidence") or []),
                    "warnings": item.get("warnings") or [],
                },
                error_text=None if item.get("ok") else str(item.get("summary") or "Agent failed"),
            ))
            trace.write(f"[{item.get('agent')}] ok={item.get('ok')} {item.get('summary', '')}\n")

        citations: list[SourceModel] = []
        for item in data.get("results") or []:
            for ev in (item.get("evidence") or []):
                if isinstance(ev, dict):
                    title = str(ev.get("source_name") or ev.get("type") or ev.get("entity_id") or "evidence")
                    href = str(ev.get("source_path") or ev.get("href") or "#")
                    citations.append(SourceModel(title=title, href=href))
        seen: set[tuple[str, str]] = set()
        uniq: list[SourceModel] = []
        for c in citations:
            key = (c.title, c.href)
            if key in seen:
                continue
            seen.add(key)
            uniq.append(c)
        if uniq:
            sources(uniq[:12])

        ui.markdown(str(data.get("summary") or "No summary returned.")).classes("text-sm")
        ui.label(str(data.get("disclaimer") or "Review-support output only; not a legal determination of guilt.")).classes("text-xs text-grey-6")

        if "report_agent" in (data.get("plan") or []):
            approval_id = str((data.get("context") or {}).get("filing_id") or "manual-review")
            confirmation(
                approval=ToolApproval(id=approval_id),
                state=ToolState.APPROVAL_REQUESTED,
                title="Record STR reviewer decision?",
                description="Human approval required. This records an audited decision; it does not auto-submit to a regulator.",
                on_decide=lambda d: asyncio.create_task(_record_decision(d, trace)),
                request_label="Approve (record)",
                reject_label="Reject (record)",
            )


async def _record_decision(decision: ToolApproval, trace: Terminal) -> None:
    filing_id = str(decision.id)
    if not filing_id.isdigit():
        ui.notify("No filing_id available to record decision (draft first).", type="warning")
        trace.write(f"[decision] skipped (no filing_id): {filing_id}\n")
        return
    try:
        result = await _post_json(f"/api/str/{filing_id}/decision", {"approved": bool(decision.approved), "reason": decision.reason or ""})
        trace.write(f"[decision] {result}\n")
        ui.notify("Decision recorded (audited)", type="positive" if decision.approved else "warning")
    except Exception as e:
        trace.write(f"[decision-error] {e}\n")
        ui.notify(f"Decision record failed: {e}", type="negative")
