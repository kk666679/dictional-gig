"""Port of reasoning.tsx — collapsible chain-of-thought with auto open/close."""

from __future__ import annotations

import asyncio
import time

from nicegui import ui

from ..base import shimmer
from ..models import ReasoningModel

AUTO_CLOSE_DELAY = 1.0


def _summary(is_streaming: bool, duration: int | None) -> str:
    if is_streaming or duration == 0:
        return "Thinking..."
    if duration is None:
        return "Thought for a few seconds"
    return f"Thought for {duration} seconds"


def reasoning(model: ReasoningModel) -> ui.expansion:
    duration = model.duration_seconds
    start = time.monotonic() if model.is_streaming and duration is None else None
    has_streamed = model.is_streaming
    auto_closed = False

    exp = ui.expansion(value=bool(model.default_open or model.is_streaming)).classes("w-full")
    with exp:
        with exp.add_slot("header"):
            with ui.row().classes("items-center gap-2 text-sm text-grey-6"):
                ui.icon("psychology")
                summary_label = ui.label(_summary(model.is_streaming, duration))
                if model.is_streaming:
                    summary_label.classes("hidden")
                    shimmer(_summary(True, duration), duration=1)
                ui.icon("expand_more")
        body = ui.markdown(model.content or "_No reasoning provided._").classes("mt-2 text-sm text-grey-7")

    async def _end_stream() -> None:
        nonlocal duration, auto_closed
        if start is not None:
            duration = round(time.monotonic() - start)
        if has_streamed and not auto_closed:
            await asyncio.sleep(AUTO_CLOSE_DELAY)
            exp.value = False
            auto_closed = True
        summary_label.text = _summary(False, duration)

    if model.is_streaming:
        # Static render path: caller can re-render with is_streaming=False when done.
        pass
    return exp
