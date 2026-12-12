"""Shared NiceGUI base for the AI SDK UI ports."""

from __future__ import annotations

from typing import Literal

from nicegui import ui

ShimmerTag = Literal["p", "span", "div"]

_SHIMMER_CSS = """
<style>
@keyframes aml-shimmer {
  0%   { background-position: 100% center; }
  100% { background-position: 0% center; }
}
.aml-shimmer {
  display: inline-block;
  background-size: 250% 100%, auto;
  background-repeat: no-repeat, padding-box;
  background-image:
    linear-gradient(90deg,
      transparent calc(50% - var(--aml-spread, 2px)),
      var(--aml-shimmer-hi, #5b8cff),
      transparent calc(50% + var(--aml-spread, 2px))),
    linear-gradient(#71717a, #71717a);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: aml-shimmer var(--aml-duration, 2s) linear infinite;
}
</style>
"""


def install_shimmer_css() -> None:
    ui.add_head_html(_SHIMMER_CSS)


def shimmer(
    text: str,
    *,
    duration: float = 2.0,
    spread: int = 2,
    tag: ShimmerTag = "span",
    classes: str = "",
) -> ui.html:
    dynamic_spread = max(1, len(text)) * spread
    safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return ui.html(
        f'<{tag} class="aml-shimmer {classes}" '
        f'style="--aml-spread:{dynamic_spread}px;--aml-duration:{duration}s">'
        f"{safe}</{tag}>"
    )


def status_badge(state: str) -> ui.html:
    labels = {
        "approval-requested": ("Awaiting Approval", "#eab308"),
        "approval-responded": ("Responded", "#2563eb"),
        "input-available": ("Running", "#71717a"),
        "input-streaming": ("Pending", "#71717a"),
        "output-available": ("Completed", "#16a34a"),
        "output-denied": ("Denied", "#ea580c"),
        "output-error": ("Error", "#dc2626"),
    }
    label, color = labels.get(state, (state, "#71717a"))
    return ui.html(
        f'<span class="inline-flex items-center gap-1 rounded-full bg-secondary '
        f'px-2 py-0.5 text-xs" style="color:{color}">{label}</span>'
    )
