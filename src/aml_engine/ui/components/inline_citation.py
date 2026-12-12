"""Port of inline-citation.tsx — inline citation badges with details menu."""

from __future__ import annotations

import re
from urllib.parse import urlparse

from nicegui import ui

from ..models import CitationSource, InlineCitationModel


def inline_citation(model: InlineCitationModel) -> None:
    host = _hostname(model.sources[0].url) if model.sources and model.sources[0].url else "source"
    extra = len(model.sources) - 1
    label = f"{host} +{extra}" if extra > 0 else host
    trigger = ui.label(label).classes("ml-1 cursor-pointer rounded-full bg-grey-2 px-2 py-0.5 text-xs inline-block")
    with trigger:
        with ui.menu().classes("w-80 p-0"):
            ui.label(f"{len(model.sources)} source(s)").classes("text-xs text-grey-6 px-3 py-2 border-b")
            with ui.column().classes("divide-y max-h-96 overflow-auto"):
                for source in model.sources:
                    _source_body(source)


def render_with_citations(text: str, citations: dict[str, InlineCitationModel]) -> None:
    parts = re.split(r"(\[\d+\])", text)
    with ui.row().classes("gap-0 items-baseline flex-wrap text-sm"):
        for part in parts:
            match = re.fullmatch(r"\[(\d+)\]", part)
            if match and match.group(1) in citations:
                inline_citation(citations[match.group(1)])
            elif part:
                ui.label(part).classes("inline whitespace-pre-wrap")


def _source_body(source: CitationSource) -> None:
    with ui.column().classes("gap-1 p-3"):
        if source.title:
            ui.label(source.title).classes("font-medium text-sm truncate")
        if source.url:
            ui.link(source.url, source.url, new_tab=True).classes("text-xs text-grey-6 truncate break-all")
        if source.description:
            ui.label(source.description).classes("text-sm text-grey-7")
        if source.quote:
            ui.label(f"“{source.quote}”").classes("border-l-2 pl-3 text-sm text-grey-6 italic")


def _hostname(url: str | None) -> str:
    if not url:
        return "unknown"
    return urlparse(url).hostname or "unknown"
