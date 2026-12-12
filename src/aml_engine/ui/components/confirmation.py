"""Port of confirmation.tsx — human-in-the-loop approval card."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from nicegui import ui

from ..models import ToolApproval, ToolState

OnDecision = Callable[[ToolApproval], Awaitable[None] | None]


def confirmation(
    *,
    approval: ToolApproval | None,
    state: ToolState,
    title: str,
    description: str,
    on_decide: OnDecision,
    request_label: str = "Approve",
    reject_label: str = "Reject",
) -> ui.card | None:
    if approval is None or state in (ToolState.INPUT_STREAMING, ToolState.INPUT_AVAILABLE):
        return None

    with ui.card().classes("w-full gap-2 border-l-4 border-blue-500 bg-blue-50") as card:
        with ui.row().classes("items-start gap-2"):
            ui.icon("info").classes("text-blue-6 mt-0.5")
            with ui.column().classes("gap-1 flex-1"):
                ui.label(title).classes("font-medium text-sm")
                ui.label(description).classes("text-xs text-grey-7")

        if state == ToolState.APPROVAL_REQUESTED:
            with ui.row().classes("justify-end gap-2 self-end mt-2"):
                ui.button(reject_label, on_click=lambda: _decide(on_decide, approval, False)).props("flat color=red size=sm")
                ui.button(request_label, on_click=lambda: _decide(on_decide, approval, True)).props("color=primary size=sm")
        elif approval.approved is True and state in (ToolState.APPROVAL_RESPONDED, ToolState.OUTPUT_DENIED, ToolState.OUTPUT_AVAILABLE):
            with ui.row().classes("items-center gap-2 mt-2"):
                ui.icon("check_circle").classes("text-green-6")
                ui.label(f"Approved by reviewer. {approval.reason or ''}".strip()).classes("text-xs text-green-8")
        elif approval.approved is False and state in (ToolState.APPROVAL_RESPONDED, ToolState.OUTPUT_DENIED, ToolState.OUTPUT_AVAILABLE):
            with ui.row().classes("items-center gap-2 mt-2"):
                ui.icon("cancel").classes("text-red-6")
                ui.label(f"Rejected. {approval.reason or ''}".strip()).classes("text-xs text-red-8")
    return card


async def _decide(on_decide: OnDecision, approval: ToolApproval, approved: bool) -> None:
    decision = approval.model_copy(update={"approved": approved})
    result = on_decide(decision)
    if hasattr(result, "__await__"):
        await result
