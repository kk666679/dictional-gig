"""Port of model-selector.tsx — model picker dialog."""

from __future__ import annotations

from collections.abc import Callable

from nicegui import ui

from ..models import ModelOption


def model_selector(options: list[ModelOption], *, current: str | None = None, on_change: Callable[[ModelOption], None] | None = None) -> ui.button:
    label = _label_for(options, current)
    btn = ui.button(label, icon="expand_more").props("outline dense")
    with btn:
        with ui.menu().classes("w-96 p-0"):
            search = ui.input(placeholder="Search models...").props("borderless dense").classes("w-full px-3 py-2 border-b")
            list_container = ui.column().classes("w-full max-h-96 overflow-auto")

            def render() -> None:
                query = (search.value or "").lower()
                list_container.clear()
                with list_container:
                    for opt in options:
                        hay = f"{opt.name} {opt.model_id} {opt.provider}".lower()
                        if query and query not in hay:
                            continue
                        with ui.row().classes("w-full items-center gap-2 px-3 py-2 hover:bg-grey-2 cursor-pointer").on("click", lambda o=opt: _pick(o)):
                            ui.label(opt.provider[:2].upper()).classes("text-xs font-bold text-grey-6 w-6")
                            with ui.column().classes("flex-1 gap-0"):
                                ui.label(opt.name).classes("text-sm")
                                ui.label(opt.model_id).classes("text-xs text-grey-6")
                            if opt.model_id == current:
                                ui.icon("check").classes("text-green-6")
            search.on("update:model-value", lambda _: render())
            render()

    def _pick(opt: ModelOption) -> None:
        nonlocal current
        current = opt.model_id
        btn.set_text(opt.name)
        if on_change:
            on_change(opt)
    return btn


def _label_for(options: list[ModelOption], current: str | None) -> str:
    if not current:
        return "Select model"
    for o in options:
        if o.model_id == current:
            return o.name
    return current
