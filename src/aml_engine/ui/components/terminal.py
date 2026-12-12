"""Port of terminal.tsx — ANSI-aware streaming terminal."""

from __future__ import annotations

import html
import re

from nicegui import ui


class Terminal:
    def __init__(self, *, title: str = "Terminal") -> None:
        with ui.card().classes("w-full bg-zinc-950 text-zinc-100 font-mono rounded-lg overflow-hidden"):
            with ui.row().classes("w-full items-center justify-between border-b border-zinc-800 px-4 py-2"):
                with ui.row().classes("items-center gap-2 text-sm text-zinc-400"):
                    ui.icon("terminal")
                    ui.label(title)
                ui.button(icon="content_copy", on_click=self._copy).props("flat round size=sm").classes("text-zinc-400")
            self._output = ui.html("").classes("max-h-96 overflow-auto p-4 text-sm leading-relaxed whitespace-pre-wrap break-words")
        self._raw = ""

    def write(self, chunk: str) -> None:
        self._raw += chunk
        self._output.set_content(f'<pre style="white-space:pre-wrap;margin:0">{_ansi_to_html(self._raw)}</pre>')

    def clear(self) -> None:
        self._raw = ""
        self._output.set_content("")

    async def _copy(self) -> None:
        await ui.run_javascript(f"navigator.clipboard.writeText({self._raw!r})")
        ui.notify("Copied", type="positive")


def _ansi_to_html(text: str) -> str:
    escaped = html.escape(text)
    return re.sub(r"\x1b\[[0-9;]*m", "", escaped)
