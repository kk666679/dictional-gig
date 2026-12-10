from __future__ import annotations

import os
import time

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.requests import Request
from starlette.responses import Response

REQUEST_COUNT = Counter("aml_http_requests_total", "HTTP requests", ["method", "path", "status"])
REQUEST_LATENCY = Histogram("aml_http_request_seconds", "Request latency", ["method", "path"])
FINDINGS_TOTAL = Counter("aml_findings_total", "Findings created", ["rule_id"])
CASES_CREATED_TOTAL = Counter("aml_cases_created_total", "Cases created")


class MetricsMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        method = scope.get("method", "GET")
        path = scope.get("path", "/")
        status_code = 500

        async def send_wrapper(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        with REQUEST_LATENCY.labels(method, path).time():
            try:
                await self.app(scope, receive, send_wrapper)
            finally:
                REQUEST_COUNT.labels(method, path, str(status_code)).inc()


def _client_allowed(request: Request) -> bool:
    # In production, restrict metrics to internal networks unless explicitly opened.
    if os.getenv("AML_METRICS_PUBLIC", "0") == "1":
        return True
    env = os.getenv("AML_ENV", "development").lower()
    if env != "production":
        return True
    host = (request.client.host if request.client else "") or ""
    allow = os.getenv("AML_METRICS_ALLOWLIST", "127.0.0.1,::1,10.,172.16.,172.17.,172.18.,172.19.,172.20.,172.21.,172.22.,172.23.,172.24.,172.25.,172.26.,172.27.,172.28.,172.29.,172.30.,172.31.,192.168.")
    prefixes = [p.strip() for p in allow.split(",") if p.strip()]
    return any(host.startswith(p) or host == p for p in prefixes)


def metrics_endpoint(request: Request) -> Response:
    if not _client_allowed(request):
        return Response("forbidden", status_code=403, media_type="text/plain")
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
