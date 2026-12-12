from __future__ import annotations

import os
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.middleware.base import BaseHTTPMiddleware

from aml_engine.security.auth import resolve_user_from_token


class UIAuthMiddleware(BaseHTTPMiddleware):
    """Protect mounted NiceGUI UI routes.

    API routes remain protected by FastAPI dependencies. This middleware ensures
    the browser-rendered UI (/ui/*) is not exposed without authentication.
    """

    def __init__(self, app: FastAPI):
        super().__init__(app)
        self.enabled = os.getenv("AML_UI_AUTH_REQUIRED", "1").strip().lower() not in {"0", "false", "no", "off"}
        self.login_path = "/legacy"

    async def dispatch(self, request: Request, call_next):
        if not self.enabled:
            return await call_next(request)

        path = request.url.path or "/"
        if not self._is_protected_path(path):
            return await call_next(request)

        token = request.cookies.get("aml_access_token")
        user = resolve_user_from_token(token)
        if user is not None:
            request.state.user = user
            return await call_next(request)

        # Allow explicit public next hop only to legacy login page.
        next_path = quote(path, safe="/?=&")
        if path.startswith("/ui/_nicegui"):
            return JSONResponse({"detail": "authentication required"}, status_code=401)
        return RedirectResponse(url=f"{self.login_path}?next={next_path}", status_code=302)

    @staticmethod
    def _is_protected_path(path: str) -> bool:
        # Protect mounted UI pages and NiceGUI internal endpoints/assets.
        return path == "/ui" or path.startswith("/ui/")
