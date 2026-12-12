"""Port of chain-of-thought.tsx — step-by-step reasoning trail."""

from __future__ import annotations

from nicegui import ui

from ..models import ChainOfThoughtModel, ChainStep, ChainStepStatus

_STATUS = {
    ChainStepStatus.ACTIVE: "text-black",
    ChainStepStatus.COMPLETE: "text-grey-6",
    ChainStepStatus.PENDING: "text-grey-4",
}


def chain_of_thought(model: ChainOfThoughtModel) -> ui.expansion:
    exp = ui.expansion(value=model.default_open).classes("w-full not-prose")
    with exp:
        with exp.add_slot("header"):
            with ui.row().classes("items-center gap-2 text-sm text-grey-6"):
                ui.icon("psychology")
                ui.label("Chain of Thought").classes("flex-1 text-left")
                ui.icon("expand_more")
        with ui.column().classes("mt-2 gap-3"):
            for step in model.steps:
                _step(step)
            for img in model.images:
                with ui.column().classes("mt-2 gap-2"):
                    ui.image(img.src).classes("max-h-72 w-auto rounded-lg")
                    if img.caption:
                        ui.label(img.caption).classes("text-xs text-grey-6")
    return exp


def _step(step: ChainStep) -> None:
    color = _STATUS.get(step.status, "text-grey-6")
    with ui.row().classes(f"gap-2 text-sm {color}"):
        with ui.column().classes("relative mt-0.5 shrink-0"):
            ui.icon("check_circle" if step.status == ChainStepStatus.COMPLETE else "radio_button_unchecked").classes("text-sm")
        with ui.column().classes("flex-1 gap-1 overflow-hidden"):
            ui.label(step.label)
            if step.description:
                ui.label(step.description).classes("text-xs text-grey-6")
            if step.search_results:
                with ui.row().classes("flex-wrap items-center gap-2"):
                    for result in step.search_results:
                        if result.href:
                            ui.link(result.label, result.href, new_tab=True).classes("rounded-full bg-grey-2 px-2 py-0.5 text-xs")
                        else:
                            ui.label(result.label).classes("rounded-full bg-grey-2 px-2 py-0.5 text-xs")
