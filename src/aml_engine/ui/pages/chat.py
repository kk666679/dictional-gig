"""Agent workspace page wiring AI SDK-style components to AML endpoints."""

from __future__ import annotations

from typing import Any

from nicegui import ui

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
                    trace.write(f"$ orchestrator.run\n{payload}\n\n")
                    data = await _run_agents(payload)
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


async def _run_agents(payload: dict[str, Any]) -> dict[str, Any]:
    """Run orchestrator directly (same-process) to avoid UI auth loopback issues."""
    import asyncio

    from aml_engine.agents.base import AgentTask
    from aml_engine.agents.multi_agent import MultiAgentOrchestrator

    def _run() -> dict[str, Any]:
        orch = MultiAgentOrchestrator()
        task = AgentTask(
            goal=payload.get("goal") or "",
            case_id=payload.get("case_id"),
            entity_id=payload.get("entity_id"),
            alert_id=payload.get("alert_id"),
            question=payload.get("question"),
            context=payload.get("context") or {},
        )
        result = orch.run(task)
        return result.to_dict()

    return await asyncio.to_thread(_run)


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
            confirmation(
                approval=ToolApproval(id=f"str-{(data.get('results') or [{}])[-1].get('agent','review')}"),
                state=ToolState.APPROVAL_REQUESTED,
                title="File STR draft/package?",
                description="Human approval required. Filing/submission actions must be confirmed by an authorized reviewer and recorded in audit logs.",
                on_decide=lambda d: ui.notify(
                    "Approved for filing workflow" if d.approved else "Rejected - no filing action taken",
                    type="positive" if d.approved else "warning",
                ),
                request_label="Approve and continue",
                reject_label="Reject",
            )
