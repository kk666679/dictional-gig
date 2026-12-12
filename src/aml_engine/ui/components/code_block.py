"""Port of code-block.tsx — code display with copy button."""

from __future__ import annotations

from nicegui import ui

from ..models import CodeBlockModel


def code_block(model: CodeBlockModel) -> ui.card:
    with ui.card().classes("w-full border rounded-md overflow-hidden gap-0 p-0") as card:
        if model.filename:
            with ui.row().classes("items-center justify-between border-b bg-grey-1 px-3 py-2 text-xs w-full"):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("description")
                    ui.label(model.filename).classes("font-mono")
                ui.button(icon="content_copy", on_click=lambda: _copy(model.code)).props("flat round size=sm")
        ui.code(model.code, language=model.language).classes("w-full text-sm p-4")
    return card


async def _copy(code: str) -> None:
    await ui.run_javascript(f"navigator.clipboard.writeText({code!r})")
    ui.notify("Copied", type="positive")
