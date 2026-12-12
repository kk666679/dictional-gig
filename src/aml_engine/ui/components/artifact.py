"""Port of artifact.tsx — reviewable deliverable container."""

from __future__ import annotations

from collections.abc import Callable

from nicegui import ui

from ..models import ArtifactAction, ArtifactModel

_STATUS_BADGE = {
    "draft": ("DRAFT", "background:#fef3c7;color:#92400e"),
    "pending_review": ("PENDING REVIEW", "background:#dbeafe;color:#1e40af"),
    "approved": ("APPROVED", "background:#dcfce7;color:#166534"),
    "rejected": ("REJECTED", "background:#fee2e2;color:#991b1b"),
    "filed": ("FILED", "background:#1f2937;color:white"),
}


def artifact(
    model: ArtifactModel,
    *,
    actions: list[ArtifactAction] | None = None,
    on_action: Callable[[str, ArtifactModel], None] | None = None,
    on_close: Callable[[], None] | None = None,
) -> ui.card:
    with ui.card().classes("w-full gap-0 p-0 border rounded-lg overflow-hidden") as card:
        with ui.row().classes("items-start justify-between border-b bg-grey-1 px-4 py-3 w-full"):
            with ui.column().classes("gap-1 min-w-0 flex-1"):
                with ui.row().classes("items-center gap-2"):
                    ui.label(model.title).classes("font-medium text-sm truncate")
                    label, style = _STATUS_BADGE.get(model.status, ("UNKNOWN", "background:#eee;color:#333"))
                    ui.html(f'<span class="rounded px-2 py-0.5 text-xs font-medium" style="{style}">{label}</span>')
                if model.description:
                    ui.label(model.description).classes("text-sm text-grey-6 truncate")
            with ui.row().classes("items-center gap-1 shrink-0"):
                for action in (actions or []):
                    _action_button(action, on_click=lambda a=action: (on_action(a.id, model) if on_action else None))
                if on_close:
                    ui.button(icon="close", on_click=on_close).props("flat round size=sm")

        with ui.column().classes("flex-1 overflow-auto p-4 w-full"):
            if model.content_type == "markdown":
                ui.markdown(model.content).classes("text-sm")
            elif model.content_type == "json":
                ui.code(model.content, language="json").classes("w-full text-xs")
            elif model.content_type == "pdf_url" and model.downloadable_url:
                ui.link("Open PDF", model.downloadable_url, new_tab=True)
            else:
                ui.label(model.content).classes("text-sm whitespace-pre-wrap")

        if model.downloadable_url and model.content_type != "pdf_url":
            with ui.row().classes("items-center justify-between border-t px-4 py-2 text-xs w-full"):
                ui.label(f"Created {model.created_at:%Y-%m-%d %H:%M}").classes("text-grey-5")
                ui.link("Download", model.downloadable_url, new_tab=True).classes("text-blue-6")
    return card


def _action_button(action: ArtifactAction, *, on_click) -> None:
    btn = ui.button(action.label, icon=action.icon, on_click=on_click).props("flat dense")
    if action.kind == "primary":
        btn.props("color=primary")
    elif action.kind == "danger":
        btn.props("color=red")
    if action.tooltip:
        with btn:
            ui.tooltip(action.tooltip)
