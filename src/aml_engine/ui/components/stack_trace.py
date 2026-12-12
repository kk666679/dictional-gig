"""Ports of stack-trace.tsx and test-results.tsx (batch 1 remainder)."""

from __future__ import annotations

import re

from nicegui import ui

from ..models import ParsedStackTrace, StackFrame, TestResultsSummaryModel, TestStatus

_FRAME_PARENS = re.compile(r"^at\s+(.+?)\s+\((.+):(\d+):(\d+)\)$")
_FRAME_BARE = re.compile(r"^at\s+(.+):(\d+):(\d+)$")


def parse_stack_trace(raw: str) -> ParsedStackTrace:
    lines = [l for l in raw.splitlines() if l.strip()]
    if not lines:
        return ParsedStackTrace(error_message=raw, raw=raw)
    first = lines[0].strip()
    m = re.match(r"^(\w+Error|Error):\s*(.*)$", first)
    error_type = m.group(1) if m else None
    error_message = m.group(2) if m else first
    frames: list[StackFrame] = []
    for line in lines[1:]:
        s = line.strip()
        if not s.startswith("at "):
            continue
        fm = _FRAME_PARENS.match(s) or _FRAME_BARE.match(s)
        frames.append(StackFrame(
            raw=s,
            function_name=fm.group(1) if fm else None,
            file_path=fm.group(2) if fm else None,
            line_number=int(fm.group(3)) if fm else None,
            column_number=int(fm.group(4)) if fm else None,
            is_internal=bool(fm and ("node_modules" in (fm.group(2) or "") or (fm.group(2) or "").startswith("node:"))),
        ))
    return ParsedStackTrace(error_type=error_type, error_message=error_message, frames=frames, raw=raw)


def stack_trace(raw: str) -> ui.expansion:
    parsed = parse_stack_trace(raw)
    exp = ui.expansion().classes("w-full border rounded-lg font-mono text-sm")
    with exp:
        with exp.add_slot("header"):
            with ui.row().classes("items-center gap-3"):
                ui.icon("warning").classes("text-red-6")
                if parsed.error_type:
                    ui.label(parsed.error_type).classes("font-semibold text-red-6")
                ui.label(parsed.error_message).classes("truncate")
                ui.icon("expand_more")
        with ui.column().classes("p-3 gap-1"):
            for frame in parsed.frames:
                with ui.row().classes("text-xs gap-1"):
                    ui.label("at").classes("text-grey-5")
                    if frame.function_name:
                        ui.label(frame.function_name)
                    if frame.file_path:
                        ui.label(f"({frame.file_path}:{frame.line_number}:{frame.column_number})").classes("text-grey-6")
    return exp


def test_results(summary: TestResultsSummaryModel, suites: list) -> ui.card:
    with ui.card().classes("w-full border rounded-lg") as card:
        with ui.row().classes("justify-between border-b px-4 py-3 w-full"):
            with ui.row().classes("gap-3"):
                ui.badge(f"{summary.passed} passed").props("color=green")
                if summary.failed:
                    ui.badge(f"{summary.failed} failed").props("color=red")
                if summary.skipped:
                    ui.badge(f"{summary.skipped} skipped").props("color=amber")
            if summary.duration_ms is not None:
                ui.label(f"{summary.duration_ms / 1000:.2f}s").classes("text-sm text-grey-6")
        for suite in suites:
            with ui.expansion(getattr(suite, "name", "Suite")).classes("w-full"):
                for case in getattr(suite, "tests", []):
                    with ui.row().classes("items-center gap-2 px-4 py-2 text-sm"):
                        _status_icon(case.status)
                        ui.label(case.name).classes("flex-1")
                        if case.duration_ms is not None:
                            ui.label(f"{case.duration_ms}ms").classes("text-xs text-grey-6")
    return card


def _status_icon(status: TestStatus) -> None:
    icon = {
        TestStatus.PASSED: ("check_circle", "text-green-6"),
        TestStatus.FAILED: ("cancel", "text-red-6"),
        TestStatus.SKIPPED: ("radio_button_unchecked", "text-amber-7"),
        TestStatus.RUNNING: ("radio_button_checked", "text-blue-6"),
    }[status]
    ui.icon(icon[0]).classes(icon[1])
