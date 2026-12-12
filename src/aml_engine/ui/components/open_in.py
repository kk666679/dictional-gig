"""Adapted from open-in-chat.tsx — escalation/export menu for AML workflows."""

from __future__ import annotations

from collections.abc import Callable

from nicegui import ui


def open_in(query: str, *, actions: dict[str, Callable[[str], None]] | None = None) -> ui.button:
    default_actions = {
        "Escalate to senior analyst": lambda q: ui.notify(f"Escalated: {q[:40]}...", type="positive"),
        "Open in case workspace": lambda q: ui.notify("Opening case workspace..."),
        "Export to STR workspace": lambda q: ui.notify("Exported to STR workspace"),
    }
    actions = actions or default_actions
    btn = ui.button("Actions", icon="expand_more").props("outline dense")
    with btn:
        with ui.menu():
            for label, handler in actions.items():
                ui.menu_item(label, lambda h=handler: h(query))
    return btn
