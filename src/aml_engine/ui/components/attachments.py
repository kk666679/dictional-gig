"""Port of attachments.tsx — evidence file display."""

from __future__ import annotations

from collections.abc import Callable

from nicegui import ui

from ..models import AttachmentMediaCategory, AttachmentModel, AttachmentVariant

_ICON_BY_CATEGORY = {
    AttachmentMediaCategory.IMAGE: "image",
    AttachmentMediaCategory.VIDEO: "videocam",
    AttachmentMediaCategory.AUDIO: "audiotrack",
    AttachmentMediaCategory.DOCUMENT: "description",
    AttachmentMediaCategory.SOURCE: "public",
    AttachmentMediaCategory.UNKNOWN: "attach_file",
}


def attachments(items: list[AttachmentModel], *, variant: AttachmentVariant = AttachmentVariant.GRID, on_remove: Callable[[AttachmentModel], None] | None = None) -> ui.element:
    if not items:
        return ui.label("No attachments").classes("p-4 text-grey-5 text-sm")

    if variant == AttachmentVariant.LIST:
        with ui.column().classes("flex flex-col gap-2 w-full") as root:
            for att in items:
                _list_item(att, on_remove=on_remove)
        return root

    with ui.row().classes("flex flex-wrap gap-2") as root:
        for att in items:
            if variant == AttachmentVariant.INLINE:
                _inline_item(att, on_remove=on_remove)
            else:
                _grid_item(att, on_remove=on_remove)
    return root


def _preview(att: AttachmentModel, *, size: str = "text-base") -> None:
    if att.category == AttachmentMediaCategory.IMAGE and att.url:
        ui.image(att.url).classes("w-full h-full object-cover")
    elif att.category == AttachmentMediaCategory.VIDEO and att.url:
        ui.html(f'<video src="{att.url}" style="width:100%;height:100%;object-fit:cover" muted></video>')
    else:
        ui.icon(_ICON_BY_CATEGORY.get(att.category, "attach_file")).classes(f"{size} text-grey-6")


def _grid_item(att: AttachmentModel, *, on_remove) -> None:
    with ui.element("div").classes("relative w-24 h-24 rounded-lg overflow-hidden border bg-grey-2 cursor-pointer"):
        _preview(att)
        if att.category != AttachmentMediaCategory.IMAGE:
            with ui.column().classes("absolute inset-0 items-center justify-center gap-1"):
                ui.label(att.label).classes("text-xs text-center px-1 truncate max-w-full")
        if on_remove:
            with ui.element("div").classes("absolute top-1 right-1"):
                ui.button(icon="close", on_click=lambda: on_remove(att)).props("flat round size=xs dense")


def _inline_item(att: AttachmentModel, *, on_remove) -> None:
    with ui.row().classes("inline-flex items-center gap-1.5 rounded-md border px-1.5 h-8 cursor-pointer hover:bg-grey-2"):
        with ui.element("span").classes("w-5 h-5 rounded bg-white flex items-center justify-center"):
            _preview(att, size="text-xs")
        ui.label(att.label).classes("text-sm font-medium truncate max-w-40")
        if on_remove:
            ui.button(icon="close", on_click=lambda: on_remove(att)).props("flat round size=xs dense")


def _list_item(att: AttachmentModel, *, on_remove) -> None:
    with ui.row().classes("w-full items-center gap-3 rounded-lg border p-3 hover:bg-grey-1"):
        with ui.element("div").classes("w-12 h-12 rounded bg-grey-2 flex items-center justify-center overflow-hidden shrink-0"):
            _preview(att, size="text-xl")
        with ui.column().classes("flex-1 gap-0 min-w-0"):
            ui.label(att.label).classes("text-sm truncate")
            if att.media_type:
                ui.label(att.media_type).classes("text-xs text-grey-6 truncate")
        if on_remove:
            ui.button(icon="close", on_click=lambda: on_remove(att)).props("flat round size=sm").classes("shrink-0")
