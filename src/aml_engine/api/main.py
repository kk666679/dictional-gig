from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, ORJSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from aml_engine.api.routes import (
    alerts,
    auth,
    agents,
    assistant,
    audit,
    dashboard,
    edd,
    evaluation,
    evidence,
    exports,
    graph,
    health,
    intelligence,
    investigations,
    jobs,
    mcp,
    rag,
    rules,
    scans,
    str_tracking,
    transactions,
)
from aml_engine.api.ui_auth import UIAuthMiddleware
from aml_engine.core.config import get_config, validate_runtime_security
from aml_engine.core.logging import configure_logging
from aml_engine.database.init import init_db
from aml_engine.observability.metrics import MetricsMiddleware, metrics_endpoint
from aml_engine.ui.mount import mount_nicegui

configure_logging()
app = FastAPI(title="AML Transaction Intelligence", version="0.4.0", default_response_class=ORJSONResponse)
app.add_middleware(MetricsMiddleware)
app.add_middleware(UIAuthMiddleware)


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
    str_tracking,
    intelligence,
    rules,
    exports,
    graph,
    rag,
    agents,
    evaluation,
    mcp,
    assistant,
    audit,
):
    app.include_router(r.router)

STATIC = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")
UI_MOUNTED = mount_nicegui(app)


@app.get("/legacy", include_in_schema=False)
def legacy_dashboard():
    return FileResponse(STATIC / "index.html")


@app.get("/dashboard", include_in_schema=False)
def dashboard_redirect():
    if UI_MOUNTED:
        return RedirectResponse(url="/ui/dashboard")
    return FileResponse(STATIC / "index.html")


@app.get("/workspace", include_in_schema=False)
def workspace_redirect():
    if UI_MOUNTED:
        return RedirectResponse(url="/ui/workspace")
    return RedirectResponse(url="/legacy")


@app.get("/str-review", include_in_schema=False)
def str_review_redirect():
    if UI_MOUNTED:
        return RedirectResponse(url="/ui/str-review")
    return RedirectResponse(url="/legacy")


@app.get("/", include_in_schema=False)
def index():
    if UI_MOUNTED:
        return RedirectResponse(url="/ui/")
    return FileResponse(STATIC / "index.html")


if not UI_MOUNTED:
    @app.get("/ui/{path:path}", include_in_schema=False)
    async def ui_disabled(path: str):
        return JSONResponse({"detail": "UI layer disabled"}, status_code=404)
