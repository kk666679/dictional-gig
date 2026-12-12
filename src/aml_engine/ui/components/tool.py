"""Port of tool.tsx — tool-call display with status badge, params, output."""

from __future__ import annotations

import json

from nicegui import ui

from ..base import status_badge
from ..models import ToolPart


def tool(part: ToolPart, *, default_open: bool = False) -> ui.expansion:
    name = part.tool_name or "-".join(part.type.split("-")[1:]) or part.type
    exp = ui.expansion(value=default_open).classes("w-full border rounded-md")
    with exp:
        with exp.add_slot("header"):
            with ui.row().classes("items-center justify-between w-full"):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("build").classes("text-grey-6")
                    ui.label(name).classes("font-medium text-sm")
                    status_badge(part.state.value)
                ui.icon("expand_more").classes("text-grey-6")

        if part.input:
            ui.label("Parameters").classes("text-xs uppercase tracking-wide text-grey-6")
            ui.code(json.dumps(part.input, indent=2, default=str), language="json").classes("w-full text-xs")

        if part.error_text:
            ui.label("Error").classes("text-xs uppercase tracking-wide text-red-6")
            ui.label(part.error_text).classes("text-xs text-red-6")
        elif part.output is not None:
            ui.label("Result").classes("text-xs uppercase tracking-wide text-grey-6")
            if isinstance(part.output, (dict, list)):
                ui.code(json.dumps(part.output, indent=2, default=str), language="json").classes("w-full text-xs")
            else:
                ui.code(str(part.output)).classes("w-full text-xs")
    return exp
