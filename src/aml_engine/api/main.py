"""ASGI entrypoint for AML Transaction Intelligence API."""

import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from aml_engine.api.routes import (
    alerts,
    auth,
    agents,
    assistant,
    audit,
    dashboard,
    edd,
    entities,
    evaluation,
    evidence,
    exports,
    graph,
    health,
    intelligence,
    investigations,
    jobs,
    mcp,
    minimax_h3,
    platform,
    rag,
    rules,
    scans,
    str_tracking,
    transactions,
)
from aml_engine.core.config import get_config, validate_runtime_security
from aml_engine.core.logging import configure_logging
from aml_engine.database.init import init_db
from aml_engine.observability.metrics import MetricsMiddleware, metrics_endpoint

configure_logging()
app = FastAPI(title="AML Transaction Intelligence", version="0.4.0")
app.add_middleware(MetricsMiddleware)


@app.middleware("http")
async def tenant_context(request: Request, call_next):
    # Multi-tenancy hook: accept org header and expose in request.state (single-tenant default)
    cfg = get_config()
    request.state.org_id = request.headers.get("X-Org-Id") or cfg.app.default_org
    response = await call_next(request)
    response.headers["X-Org-Id"] = str(request.state.org_id)
    return response


@app.on_event("startup")
def _startup():
    cfg = get_config()
    issues = validate_runtime_security(cfg)
    strict = cfg.security.strict_security or cfg.security.require_strong_jwt_secret or cfg.is_production
    if issues and strict:
        raise RuntimeError("; ".join(issues))
    init_db()


app.add_route("/metrics", metrics_endpoint)
for r in (
    health,
    auth,
    transactions,
    alerts,
    investigations,
    evidence,
    jobs,
    dashboard,
    scans,
    edd,
    entities,
    str_tracking,
    intelligence,
    rules,
    exports,
    graph,
    rag,
    agents,
    evaluation,
    mcp,
    minimax_h3,
    assistant,
    audit,
    platform,
):
    app.include_router(r.router)

import os

FRONTEND_DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"
FRONTEND_INDEX = FRONTEND_DIST / "index.html"
_UI_ENABLED = os.getenv("AML_UI_ENABLED", "1").strip().lower() not in {"0", "false", "no", "off"}
FRONTEND_WORKBENCH = _UI_ENABLED and FRONTEND_DIST.exists() and FRONTEND_INDEX.exists()
if FRONTEND_WORKBENCH:
    assets = FRONTEND_DIST / "assets"
    if assets.exists():
        app.mount("/workbench/assets", StaticFiles(directory=assets), name="workbench-assets")


@app.get("/workbench", include_in_schema=False)
def workbench_root():
    if FRONTEND_WORKBENCH:
        return FileResponse(FRONTEND_INDEX)
    return JSONResponse({"detail": "Frontend workbench not built. Run npm run build in frontend/."}, status_code=404)


@app.get("/workbench/{path:path}", include_in_schema=False)
def workbench_spa(path: str):
    if not FRONTEND_WORKBENCH:
        return JSONResponse({"detail": "Frontend workbench not built. Run npm run build in frontend/."}, status_code=404)
    candidate = (FRONTEND_DIST / path).resolve()
    if path and FRONTEND_DIST in candidate.parents and candidate.is_file():
        return FileResponse(candidate)
    return FileResponse(FRONTEND_INDEX)


app.state.frontend_workbench = FRONTEND_WORKBENCH


@app.get("/login", include_in_schema=False)
def login_redirect():
    if FRONTEND_WORKBENCH:
        return FileResponse(FRONTEND_INDEX)
    return JSONResponse({"detail": "No login UI available. Build frontend/."}, status_code=404)


@app.get("/", include_in_schema=False)
def index():
    if FRONTEND_WORKBENCH:
        return FileResponse(FRONTEND_INDEX)
    return JSONResponse({"detail": "Frontend workbench not built. Run npm run build in frontend/."}, status_code=404)


@app.get("/dashboard", include_in_schema=False)
def dashboard_redirect():
    if FRONTEND_WORKBENCH:
        return FileResponse(FRONTEND_INDEX)
    return JSONResponse({"detail": "No UI available. Build frontend/."}, status_code=404)


@app.get("/workspace", include_in_schema=False)
def workspace_redirect():
    if FRONTEND_WORKBENCH:
        return FileResponse(FRONTEND_INDEX)
    return JSONResponse({"detail": "No UI available. Build frontend/."}, status_code=404)


@app.get("/str-review", include_in_schema=False)
def str_review_redirect():
    if FRONTEND_WORKBENCH:
        return FileResponse(FRONTEND_INDEX)
    return JSONResponse({"detail": "No UI available. Build frontend/."}, status_code=404)


@app.get("/ui/{path:path}", include_in_schema=False)
def ui_disabled(path: str):
    return JSONResponse({"detail": "UI layer disabled"}, status_code=404)
