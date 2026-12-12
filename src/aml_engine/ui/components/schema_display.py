"""Port of schema-display.tsx — collapsible OpenAPI-style schema view."""

from __future__ import annotations

from nicegui import ui

from ..models import HttpMethod, SchemaDisplayModel, SchemaParameter, SchemaProperty

_METHOD_COLORS = {
    HttpMethod.GET: "#16a34a",
    HttpMethod.POST: "#2563eb",
    HttpMethod.PUT: "#ea580c",
    HttpMethod.PATCH: "#ca8a04",
    HttpMethod.DELETE: "#dc2626",
}


def schema_display(model: SchemaDisplayModel) -> ui.card:
    with ui.card().classes("w-full border rounded-lg overflow-hidden") as card:
        with ui.row().classes("items-center gap-3 border-b px-4 py-3"):
            color = _METHOD_COLORS.get(model.method, "#71717a")
            ui.html(
                f'<span class="rounded px-2 py-0.5 text-xs font-mono" '
                f'style="background:{color}22;color:{color}">{model.method.value}</span>'
            )
            ui.label(model.path).classes("font-mono text-sm")
        if model.description:
            ui.label(model.description).classes("border-b px-4 py-3 text-sm text-grey-6")
        if model.parameters:
            with ui.expansion(f"Parameters ({len(model.parameters)})").classes("w-full"):
                for p in model.parameters:
                    _parameter_row(p)
        if model.request_body:
            with ui.expansion("Request Body").classes("w-full"):
                for p in model.request_body:
                    _property_row(p)
        if model.response_body:
            with ui.expansion("Response").classes("w-full"):
                for p in model.response_body:
                    _property_row(p)
    return card


def _parameter_row(p: SchemaParameter) -> None:
    with ui.row().classes("items-center gap-2 px-4 py-2 pl-10"):
        ui.label(p.name).classes("font-mono text-sm")
        ui.badge(p.type).props("outline")
        if p.location:
            ui.badge(p.location)
        if p.required:
            ui.badge("required").props("color=red")


def _property_row(p: SchemaProperty, depth: int = 0) -> None:
    pad = 40 + depth * 16
    with ui.row().classes("items-center gap-2 py-2").style(f"padding-left:{pad}px"):
        ui.label(p.name).classes("font-mono text-sm")
        ui.badge(p.type).props("outline")
        if p.required:
            ui.badge("required").props("color=red")
    for child in p.properties:
        _property_row(child, depth + 1)
    if p.items is not None:
        _property_row(p.items, depth + 1)
