"""Port of image.tsx — base64 image render."""

from nicegui import ui

from ..models import ImageModel


def image(model: ImageModel) -> ui.image:
    return ui.image(f"data:{model.media_type};base64,{model.base64}").classes("h-auto max-w-full rounded-md").props(f'alt="{model.alt}"')
