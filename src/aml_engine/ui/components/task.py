"""Port of task.tsx — collapsible task with nested item files."""

from __future__ import annotations

from nicegui import ui

from ..models import TaskModel


def task(model: TaskModel) -> ui.expansion:
    exp = ui.expansion(value=model.default_open).classes("w-full")
    with exp:
        with exp.add_slot("header"):
            with ui.row().classes("items-center gap-2 text-sm text-grey-6"):
                ui.icon("search")
                ui.label(model.title)
                ui.icon("expand_more")
        with ui.column().classes("mt-4 gap-2 border-l-2 pl-4"):
            for item in model.items:
                with ui.column().classes("gap-1"):
                    ui.label(item.label).classes("text-sm text-grey-7")
                    if item.files:
                        with ui.row().classes("gap-1 flex-wrap"):
                            for f in item.files:
                                ui.badge(f).props("outline color=grey-7")
    return exp
