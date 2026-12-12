"""Port of environment-variables.tsx — config panel with value masking."""

from __future__ import annotations

from nicegui import ui

from ..models import EnvVar


class EnvVarPanel:
    def __init__(self, vars_: list[EnvVar]) -> None:
        self._vars = vars_
        self._show = False
        with ui.card().classes("w-full border rounded-lg gap-0 p-0") as self._root:
            self._render()

    def _render(self) -> None:
        self._root.clear()
        with self._root:
            with ui.row().classes("items-center justify-between border-b px-4 py-3 w-full"):
                ui.label("Configuration").classes("font-medium text-sm")
                ui.button(icon="visibility" if self._show else "visibility_off", on_click=self._toggle).props("flat round size=sm")
            with ui.column().classes("divide-y w-full"):
                for v in self._vars:
                    with ui.row().classes("items-center justify-between gap-4 px-4 py-3 w-full"):
                        with ui.row().classes("items-center gap-2"):
                            ui.label(v.name).classes("font-mono text-sm")
                            if v.required:
                                ui.badge("Required").props("color=orange")
                        ui.label(v.value if self._show else "•" * min(len(v.value), 20)).classes("font-mono text-sm text-grey-6")

    def _toggle(self) -> None:
        self._show = not self._show
        self._render()
