"""Port of sources.tsx — collapsible RAG source list."""

from __future__ import annotations

from nicegui import ui

from ..models import SourceModel


def sources(items: list[SourceModel]) -> ui.expansion:
    exp = ui.expansion().classes("w-fit text-xs")
    with exp:
        with exp.add_slot("header"):
            with ui.row().classes("items-center gap-2"):
                ui.label(f"Used {len(items)} sources").classes("font-medium")
                ui.icon("expand_more")
        with ui.column().classes("mt-3 gap-2 w-fit"):
            for src in items:
                with ui.row().classes("items-center gap-2"):
                    ui.icon("menu_book")
                    ui.link(src.title, src.href, new_tab=True).classes("font-medium")
    return exp
