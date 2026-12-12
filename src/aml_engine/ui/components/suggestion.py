"""Port of suggestion.tsx — horizontal quick-action chips."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

from nicegui import ui


def suggestions(items: list[str], on_click: Callable[[str], object] | None = None) -> ui.row:
    with ui.row().classes("items-center gap-2 w-full overflow-x-auto flex-nowrap py-1") as row:
        for text in items:
            async def _handle(t=text) -> None:
                if on_click is None:
                    return
                result = on_click(t)
                if asyncio.iscoroutine(result):
                    await result
            ui.button(text, on_click=_handle).props("outline rounded size=sm").classes("cursor-pointer px-4")
    return row
