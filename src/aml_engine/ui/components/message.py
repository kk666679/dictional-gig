"""Port of message.tsx — role-styled message with branch navigation."""

from __future__ import annotations

from nicegui import ui

from ..models import MessageModel


class MessageView:
    def __init__(self, model: MessageModel) -> None:
        self.model = model
        self._branch_index = max(0, min(model.active_branch, max(0, len(model.branches) - 1)))
        is_user = model.role == "user"
        with ui.column().classes("w-full max-w-[95%] gap-2 " + ("ml-auto items-end" if is_user else "items-start")):
            with ui.card().classes("w-fit max-w-full gap-2 overflow-hidden px-4 py-3 " + ("bg-grey-2" if is_user else "bg-transparent shadow-none")).props("flat bordered") as self._body:
                self._md = ui.markdown(self._current_content()).classes("text-sm")
            if len(self.model.branches) > 1:
                with ui.row().classes("items-center gap-1 text-xs text-grey-6"):
                    ui.button(icon="chevron_left", on_click=self._prev).props("flat round size=sm")
                    self._page_label = ui.label(f"{self._branch_index + 1} of {len(self.model.branches)}").classes("px-2")
                    ui.button(icon="chevron_right", on_click=self._next).props("flat round size=sm")

    def _current_content(self) -> str:
        if not self.model.branches:
            return self.model.content
        return self.model.branches[self._branch_index].content

    def _prev(self) -> None:
        n = len(self.model.branches)
        self._branch_index = (self._branch_index - 1) % n
        self._sync()

    def _next(self) -> None:
        n = len(self.model.branches)
        self._branch_index = (self._branch_index + 1) % n
        self._sync()

    def _sync(self) -> None:
        self._md.content = self._current_content()
        self._page_label.set_text(f"{self._branch_index + 1} of {len(self.model.branches)}")
