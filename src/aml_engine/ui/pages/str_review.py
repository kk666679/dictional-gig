"""STR review page — HITL flow for draft review and filing approval."""

from __future__ import annotations

import asyncio

import httpx
from nicegui import app, ui

from aml_engine.ui.base import install_shimmer_css
from aml_engine.ui.components import (
    agent,
    artifact,
    attachments,
    chain_of_thought,
    confirmation,
    sources,
)
from aml_engine.ui.models import (
    AgentModel,
    AgentToolSchema,
    ArtifactAction,
    ArtifactModel,
    AttachmentModel,
    AttachmentVariant,
    ChainOfThoughtModel,
    ChainStep,
    ChainStepStatus,
    SourceModel,
    ToolApproval,
    ToolState,
)


def _auth_headers() -> dict[str, str]:
    token = app.storage.user.get("aml_access_token")
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


async def _record_decision(decision: ToolApproval, case_id: str) -> None:
    filing_id = str(decision.id)
    # Demo behavior: if no numeric filing id is present, create a draft then record decision.
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            headers = _auth_headers()
            if not filing_id.isdigit():
                draft = await client.post("http://127.0.0.1:8000/api/str/draft", json={
                    "case_id": case_id,
                    "narrative": "UI-generated draft placeholder; analyst must review before filing.",
                }, headers=headers)
                draft.raise_for_status()
                filing_id = str(draft.json().get("id"))
            r = await client.post(f"http://127.0.0.1:8000/api/str/{filing_id}/decision", json={
                "approved": bool(decision.approved),
                "reason": decision.reason or "",
            }, headers=headers)
            r.raise_for_status()
        ui.notify(f"Decision recorded for filing {filing_id}", type="positive" if decision.approved else "warning")
    except Exception as e:
        ui.notify(f"Decision record failed: {e}", type="negative")


def build_str_review_page() -> None:
    @ui.page("/str-review")
    def _page(case_id: str = "CASE-API-1") -> None:
        install_shimmer_css()
        ui.page_title(f"STR Review — {case_id}")

        with ui.column().classes("max-w-4xl mx-auto w-full gap-6 p-6"):
            with ui.row().classes("w-full items-center justify-between flex-wrap gap-2"):
                ui.label(f"STR Review — {case_id}").classes("text-xl font-semibold")
                with ui.row().classes("gap-2"):
                    ui.link("Dashboard", "/ui/").classes("text-sm")
                    ui.link("Agent workspace", "/ui/workspace").classes("text-sm")
            ui.label(
                "Review-support only. No guilt determination. Human approval required before filing."
            ).classes("text-xs text-amber-9 bg-amber-1 rounded px-3 py-2")

            chain_of_thought(ChainOfThoughtModel(steps=[
                ChainStep(label="Entity resolved", status=ChainStepStatus.COMPLETE),
                ChainStep(label="Screening completed (review required)", status=ChainStepStatus.COMPLETE),
                ChainStep(label="Risk assessed and evidence collected", status=ChainStepStatus.COMPLETE),
                ChainStep(label="Draft STR narrative generated", status=ChainStepStatus.COMPLETE),
            ], default_open=True))

            ui.label("Agents run").classes("font-medium text-sm")
            with ui.column().classes("gap-2 w-full"):
                agent(AgentModel(
                    name="triage_agent",
                    model="deterministic",
                    tools=[AgentToolSchema(name="screen_entity"), AgentToolSchema(name="triage_entity"), AgentToolSchema(name="query_transactions")],
                    status="ok",
                ))
                agent(AgentModel(
                    name="report_agent",
                    model="configured-llm-or-deterministic",
                    tools=[AgentToolSchema(name="draft_sar_narrative"), AgentToolSchema(name="request_str_filing")],
                    status="ok",
                ))

            ui.label("Evidence").classes("font-medium text-sm")
            attachments([
                AttachmentModel(filename="transaction_summary.json", media_type="application/json", url="#"),
                AttachmentModel(filename="screening_result.json", media_type="application/json", url="#"),
            ], variant=AttachmentVariant.LIST)

            sources([
                SourceModel(title="BNM AML/CFT Policy Document", href="https://www.bnm.gov.my/aml-cft-policy"),
                SourceModel(title="Case evidence package", href="#"),
            ])

            artifact(ArtifactModel(
                title=f"STR Draft — {case_id}",
                description="Draft narrative for analyst review. Indicators require human determination.",
                content=(
                    "## Narrative (Draft)\n\n"
                    "Review indicates indicators consistent with the selected typology based on available records. "
                    "This draft is for compliance review only and is **not** a legal determination of guilt.\n\n"
                    "- Confirm subject identity and role\n"
                    "- Validate transaction evidence and timestamps\n"
                    "- Record analyst rationale and approval decision\n"
                ),
                content_type="markdown",
                status="pending_review",
            ), actions=[
                ArtifactAction(id="approve", label="Approve", icon="check", kind="primary"),
                ArtifactAction(id="reject", label="Reject", icon="close", kind="danger"),
                ArtifactAction(id="download", label="Download", icon="download"),
            ], on_action=lambda aid, art: ui.notify(f"{aid} selected for {art.id}"))

            confirmation(
                approval=ToolApproval(id=f"STR-{case_id}"),
                state=ToolState.APPROVAL_REQUESTED,
                title=f"Record reviewer decision for {case_id}?",
                description="This records an audited human decision (approve/reject). It does not auto-submit to a regulator.",
                on_decide=lambda d: asyncio.create_task(_record_decision(d, case_id)),
                request_label="Approve (record)",
                reject_label="Reject (record)",
            )
