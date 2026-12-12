"""Port of commit.tsx — case-change log entry."""

from __future__ import annotations

from datetime import datetime, timezone

from nicegui import ui

from ..models import CommitModel


def commit(entry: CommitModel) -> ui.expansion:
    exp = ui.expansion().classes("w-full rounded-lg border")
    with exp:
        with exp.add_slot("header"):
            with ui.row().classes("items-center justify-between gap-4 p-3 w-full"):
                with ui.row().classes("items-center gap-3"):
                    ui.avatar(entry.author_initials, size="sm").classes("bg-primary text-white text-xs")
                    with ui.column().classes("gap-0"):
                        ui.label(entry.message).classes("text-sm font-medium")
                        with ui.row().classes("items-center gap-2 text-xs text-grey-6"):
                            ui.label(entry.hash[:8]).classes("font-mono")
                            ui.label("•")
                            ui.label(entry.author)
                            ui.label("•")
                            ui.label(_relative(entry.date))
                ui.icon("expand_more").classes("text-grey-6")
        with ui.column().classes("border-t p-3 gap-1"):
            for f in entry.files:
                with ui.row().classes("items-center justify-between gap-2 px-2 py-1 rounded hover:bg-grey-2 text-sm w-full"):
                    with ui.row().classes("items-center gap-2 min-w-0"):
                        ui.label(_status_letter(f.status)).classes(f"font-mono text-xs {_status_color(f.status)}")
                        ui.icon("description").classes("text-grey-6")
                        ui.label(f.path).classes("truncate font-mono text-xs")
                    with ui.row().classes("gap-1 font-mono text-xs"):
                        if f.additions:
                            ui.label(f"+{f.additions}").classes("text-green-6")
                        if f.deletions:
                            ui.label(f"-{f.deletions}").classes("text-red-6")
    return exp


def _status_letter(status: str) -> str:
    return {"added": "A", "modified": "M", "deleted": "D", "renamed": "R"}.get(status, "M")


def _status_color(status: str) -> str:
    return {"added": "text-green-6", "modified": "text-amber-7", "deleted": "text-red-6", "renamed": "text-blue-6"}.get(status, "text-grey-6")


def _relative(dt: datetime) -> str:
    now = datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    days = round((dt - now).total_seconds() / 86_400)
    if days == 0:
        return "today"
    if days == -1:
        return "yesterday"
    if days < 0:
        return f"{abs(days)} days ago"
    return f"in {days} days"
