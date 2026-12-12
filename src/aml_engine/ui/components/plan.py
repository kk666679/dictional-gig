"""Port of plan.tsx — collapsible agent plan card."""

from __future__ import annotations

from nicegui import ui

from ..base import shimmer
from ..models import PlanModel


def plan(model: PlanModel) -> ui.card:
    with ui.card().classes("w-full").props("flat bordered") as card:
        with ui.row().classes("w-full items-start justify-between no-wrap"):
            with ui.column().classes("gap-1"):
                if model.is_streaming:
                    shimmer(model.title, tag="div", classes="text-base font-medium")
                else:
                    ui.label(model.title).classes("text-base font-medium")
                if model.is_streaming:
                    shimmer(model.description, tag="div", classes="text-sm text-grey-6")
                else:
                    ui.label(model.description).classes("text-sm text-grey-6")
            toggle = ui.button(icon="unfold_more").props("flat round size=sm")

        with ui.expansion(value=not model.is_streaming).classes("w-full") as exp:
            for step in model.steps:
                ui.label(f"• {step}").classes("text-sm")
        toggle.on("click", lambda: exp.toggle())
    return card
