"""Port of checkpoint.tsx — audit trail checkpoint marker."""

from __future__ import annotations

from nicegui import ui

from ..models import CheckpointModel


def checkpoint(model: CheckpointModel, *, on_click=None) -> ui.row:
    with ui.row().classes("items-center gap-1 text-grey-6 overflow-hidden") as row:
        btn = ui.button(model.label, on_click=on_click).props("flat size=sm dense").classes("text-xs")
        if model.tooltip:
            with btn:
                ui.tooltip(model.tooltip)
        ui.separator().props("vertical").classes("h-4")
    return row
