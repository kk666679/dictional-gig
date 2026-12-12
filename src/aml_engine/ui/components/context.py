"""Port of context.tsx — context window usage & cost meter."""

from __future__ import annotations

import math

from nicegui import ui

from ..models import ContextUsageModel


def context_trigger(usage: ContextUsageModel) -> ui.button:
    pct = usage.used_tokens / usage.max_tokens if usage.max_tokens else 0
    percent_label = f"{pct * 100:.1f}%"
    with ui.button().props("flat dense") as btn:
        with ui.row().classes("items-center gap-2"):
            ui.label(percent_label).classes("text-xs text-grey-6 font-medium")
            _circle_icon(pct)
    with btn:
        with ui.menu().classes("min-w-60 p-0"):
            _header(usage)
            with ui.column().classes("p-3 gap-2"):
                _row("Input", usage.input_tokens)
                _row("Output", usage.output_tokens)
                if usage.reasoning_tokens:
                    _row("Reasoning", usage.reasoning_tokens)
                if usage.cache_tokens:
                    _row("Cache", usage.cache_tokens)
            with ui.row().classes("items-center justify-between bg-grey-2 px-3 py-2 text-xs"):
                ui.label("Total cost").classes("text-grey-6")
                ui.label(f"${usage.cost_usd_total or 0:.4f}")
    return btn


def _circle_icon(fraction: float) -> None:
    circumference = 2 * math.pi * 10
    dash = circumference * (1 - fraction)
    ui.html(
        f"""<svg width="20" height="20" viewBox="0 0 24 24" style="color:currentColor">
        <circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" stroke-width="2" opacity="0.25"/>
        <circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" stroke-width="2" opacity="0.7"
                stroke-dasharray="{circumference}" stroke-dashoffset="{dash}" stroke-linecap="round" transform="rotate(-90 12 12)"/>
        </svg>"""
    )


def _header(usage: ContextUsageModel) -> None:
    pct = usage.used_tokens / usage.max_tokens if usage.max_tokens else 0
    with ui.column().classes("w-full gap-2 p-3 border-b"):
        with ui.row().classes("items-center justify-between text-xs w-full"):
            ui.label(f"{pct * 100:.1f}%")
            ui.label(f"{_compact(usage.used_tokens)} / {_compact(usage.max_tokens)}").classes("font-mono text-grey-6")
        ui.linear_progress(pct, show_value=False).classes("h-2")


def _row(label: str, tokens: int) -> None:
    if tokens == 0:
        return
    with ui.row().classes("items-center justify-between text-xs w-full"):
        ui.label(label).classes("text-grey-6")
        ui.label(_compact(tokens))


def _compact(n: int) -> str:
    for unit, div in (("M", 1_000_000), ("k", 1_000)):
        if n >= div:
            return f"{n / div:.1f}{unit}"
    return str(n)
