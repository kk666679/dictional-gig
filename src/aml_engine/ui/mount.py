"""Mount NiceGUI UI onto the existing FastAPI app (optional dependency)."""

from __future__ import annotations

import os

from fastapi import FastAPI


def mount_nicegui(app: FastAPI) -> bool:
    """Mount NiceGUI pages at /ui when NiceGUI is installed.

    Returns True when mounted, False when NiceGUI is unavailable.
    """
    if os.getenv("AML_UI_ENABLED", "1").strip().lower() in {"0", "false", "no", "off"}:
        return False
    try:
        from nicegui import ui  # noqa: F401
    except Exception:
        return False

    try:
        from aml_engine.ui.pages.chat import build_chat_page
        from aml_engine.ui.pages.dashboard import build_dashboard_page
        from aml_engine.ui.pages.str_review import build_str_review_page

        build_dashboard_page()
        build_chat_page(api_base="")
        build_str_review_page()
        storage_secret = os.getenv("AML_UI_STORAGE_SECRET", "aml-ui-dev-secret-change-me")
        ui.run_with(app, mount_path="/ui", storage_secret=storage_secret)
        return True
    except Exception:
        # Avoid breaking the API if UI mounting fails in constrained environments.
        return False
