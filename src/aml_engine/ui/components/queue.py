"""Port of queue.tsx — pending/attached messages queue."""

from __future__ import annotations

from nicegui import ui

from ..models import QueueItemStatus, QueueMessage, QueueTodo


def queue(messages: list[QueueMessage] | None = None, todos: list[QueueTodo] | None = None) -> ui.column:
    with ui.column().classes("gap-2 rounded-xl border px-3 pt-2 pb-2 w-full") as root:
        if messages:
            with ui.expansion(f"Messages ({len(messages)})").classes("w-full"):
                for msg in messages:
                    text = " ".join(p.text or p.filename or "" for p in msg.parts).strip()
                    ui.label(text or "(empty message)").classes("text-sm truncate text-grey-6")
        if todos:
            with ui.expansion(f"Tasks ({len(todos)})").classes("w-full"):
                for todo in todos:
                    completed = todo.status == QueueItemStatus.COMPLETED
                    with ui.row().classes("items-center gap-2"):
                        ui.icon("check_circle" if completed else "radio_button_unchecked").classes("text-xs text-grey-5")
                        cls = "text-sm line-through text-grey-5" if completed else "text-sm text-grey-7"
                        ui.label(todo.title).classes(cls)
    return root
