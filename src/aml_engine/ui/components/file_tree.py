"""Port of file-tree.tsx — recursive file browser."""

from __future__ import annotations

from collections.abc import Callable

from nicegui import ui

from ..models import FileTreeNode


class FileTree:
    def __init__(self, tree: FileTreeNode, *, on_select: Callable[[str], None] | None = None, default_expanded: set[str] | None = None) -> None:
        self._tree = tree
        self._on_select = on_select
        self._expanded = set(default_expanded or set())
        with ui.card().classes("w-full border rounded-lg font-mono text-sm") as self._root:
            self._container = ui.column().classes("p-2 gap-0 w-full")
        self._render()

    def _render(self) -> None:
        self._container.clear()
        with self._container:
            roots = self._tree.children or [self._tree]
            for child in roots:
                self._render_node(child, depth=0)

    def _render_node(self, node: FileTreeNode, *, depth: int) -> None:
        pad = depth * 12
        if node.is_folder:
            expanded = node.path in self._expanded
            with ui.row().classes("w-full items-center gap-1 rounded px-2 py-1 hover:bg-grey-2 cursor-pointer").style(f"padding-left:{pad + 8}px").on("click", lambda p=node.path: self._toggle(p)):
                ui.icon("expand_more" if expanded else "chevron_right").classes("text-grey-6")
                ui.icon("folder_open" if expanded else "folder").classes("text-blue-6")
                ui.label(node.name)
            if expanded:
                for child in node.children:
                    self._render_node(child, depth=depth + 1)
        else:
            with ui.row().classes("w-full items-center gap-1 rounded px-2 py-1 hover:bg-grey-2 cursor-pointer").style(f"padding-left:{pad + 28}px").on("click", lambda p=node.path: self._select(p)):
                ui.icon(node.icon or "description").classes("text-grey-6")
                ui.label(node.name)

    def _toggle(self, path: str) -> None:
        if path in self._expanded:
            self._expanded.remove(path)
        else:
            self._expanded.add(path)
        self._render()

    def _select(self, path: str) -> None:
        if self._on_select:
            self._on_select(path)
