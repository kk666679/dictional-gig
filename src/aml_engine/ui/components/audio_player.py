"""Adapted from audio-player.tsx — inline evidence audio playback."""

from __future__ import annotations

from nicegui import ui

from ..models import AudioEvidenceModel


def audio_evidence(model: AudioEvidenceModel) -> ui.card | None:
    url = model.url
    if not url:
        ui.label("No audio source").classes("text-sm text-grey-6")
        return None
    with ui.card().classes("w-full gap-2 border rounded-lg p-3 shadow-none") as card:
        with ui.row().classes("items-center gap-2"):
            ui.icon("audiotrack").classes("text-grey-6")
            ui.label(model.title).classes("text-sm font-medium")
            if model.duration_seconds is not None:
                ui.label(_fmt_duration(model.duration_seconds)).classes("text-xs text-grey-5 ml-auto")
        ui.html(f'<audio controls preload="metadata" src="{url}" style="width:100%;height:40px"></audio>')
    return card


def _fmt_duration(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"
