"""Port of agent.tsx — auditable per-agent execution view."""

from __future__ import annotations

import json

from nicegui import ui

from ..models import AgentModel

_STATUS_STYLE = {
    "pending": ("schedule", "text-grey-6"),
    "running": ("hourglass_top", "text-blue-6"),
    "ok": ("check_circle", "text-green-6"),
    "error": ("error", "text-red-6"),
    "blocked": ("block", "text-orange-7"),
}


def agent(model: AgentModel) -> ui.card:
    with ui.card().classes("w-full border rounded-md gap-0 p-0") as card:
        with ui.row().classes("w-full items-center justify-between gap-4 p-3 border-b"):
            with ui.row().classes("items-center gap-2"):
                ui.icon("smart_toy").classes("text-grey-6")
                ui.label(model.name).classes("font-medium text-sm")
                if model.model:
                    ui.badge(model.model).props("outline").classes("font-mono text-xs")
                icon, color = _STATUS_STYLE.get(model.status, ("help", "text-grey-6"))
                ui.icon(icon).classes(color)
                if model.duration_ms is not None:
                    ui.label(f"{model.duration_ms}ms").classes("text-xs text-grey-5")

        with ui.column().classes("gap-4 p-4 w-full"):
            if model.instructions:
                ui.label("Instructions").classes("text-xs font-medium text-grey-6")
                with ui.card().classes("w-full bg-grey-1 shadow-none p-3"):
                    ui.label(model.instructions).classes("text-sm text-grey-7 whitespace-pre-wrap")
            if model.tools:
                ui.label("Tools").classes("text-xs font-medium text-grey-6")
                with ui.expansion(f"{len(model.tools)} tools").classes("w-full border rounded-md"):
                    for t in model.tools:
                        with ui.expansion(t.name or "tool").classes("w-full"):
                            if t.description:
                                ui.label(t.description).classes("text-sm text-grey-7 mb-2")
                            ui.code(json.dumps(t.input_schema or {}, indent=2), language="json").classes("w-full text-xs")
            if model.output_schema:
                ui.label("Output Schema").classes("text-xs font-medium text-grey-6")
                ui.code(model.output_schema.typescript, language="typescript").classes("w-full text-xs")
    return card
