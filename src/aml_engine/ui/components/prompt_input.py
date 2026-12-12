"""Port of prompt-input.tsx — textarea + submit/stop button."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from nicegui import ui

from ..models import PromptStatus

OnSubmit = Callable[[str], Awaitable[None] | None]


class PromptInput:
    def __init__(self, on_submit: OnSubmit, *, placeholder: str = "Ask about a case...") -> None:
        self._on_submit = on_submit
        self._status = PromptStatus.IDLE

        with ui.column().classes("w-full gap-2 p-3 border rounded-xl"):
            self._textarea = (
                ui.textarea(placeholder=placeholder)
                .props("outlined autogrow")
                .classes("w-full text-sm")
            )
            with ui.row().classes("items-center justify-between w-full"):
                self._status_label = ui.label("").classes("text-xs text-grey-6")
                self._submit_btn = ui.button(icon="send", on_click=self._submit).props("round flat").classes("size-8")

    async def _submit(self) -> None:
        text = (self._textarea.value or "").strip()
        if not text or self._status == PromptStatus.SUBMITTED:
            return
        self._textarea.value = ""
        await self._invoke(text)

    async def _invoke(self, text: str) -> None:
        self._status = PromptStatus.SUBMITTED
        self._sync_button()
        try:
            result = self._on_submit(text)
            if asyncio.iscoroutine(result):
                await result
        finally:
            self._status = PromptStatus.IDLE
            self._sync_button()

    def set_streaming(self, streaming: bool) -> None:
        self._status = PromptStatus.STREAMING if streaming else PromptStatus.IDLE
        self._sync_button()

    def _sync_button(self) -> None:
        icon = "stop" if self._status != PromptStatus.IDLE else "send"
        self._submit_btn.props(f"icon={icon}")


def prompt_input(on_submit: OnSubmit, *, placeholder: str = "Ask about a case...") -> PromptInput:
    return PromptInput(on_submit, placeholder=placeholder)
