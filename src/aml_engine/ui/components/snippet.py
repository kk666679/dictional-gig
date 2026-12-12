"""Port of snippet.tsx — code snippet with copy button."""

from __future__ import annotations

from nicegui import ui

from ..models import SnippetModel


def snippet(model: SnippetModel) -> ui.row:
    with ui.row().classes("items-center gap-1 rounded-md border px-2 py-1 font-mono w-full") as row:
        if model.label:
            ui.label(model.label).classes("text-xs text-grey-6 pl-1")
        ui.input(value=model.code).props("readonly borderless dense").classes("flex-1 text-sm")
        ui.button(icon="content_copy", on_click=lambda: _copy(model.code)).props("flat round size=sm")
    return row


async def _copy(code: str) -> None:
    await ui.run_javascript(f"navigator.clipboard.writeText({code!r})")
    ui.notify("Copied", type="positive")
