from pathlib import Path
import os
from fastapi import FastAPI, Request
from fastapi.responses import ORJSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from aml_engine.core.logging import configure_logging
from aml_engine.observability.metrics import MetricsMiddleware, metrics_endpoint
from aml_engine.database.init import init_db
from aml_engine.api.routes import (
    health, transactions, alerts, investigations, auth, evidence, jobs, dashboard,
    scans, edd, str_tracking, intelligence, rules, exports,
)

configure_logging()
app = FastAPI(title="AML Transaction Intelligence", version="0.4.0",
              default_response_class=ORJSONResponse)
app.add_middleware(MetricsMiddleware)


def validate_runtime_security() -> list[str]:
    """Return security warnings for unsafe default runtime settings."""
    issues: list[str] = []
    if os.getenv("AML_JWT_SECRET", "change-me") == "change-me":
        issues.append("AML_JWT_SECRET is using the default value")
    return issues


@app.middleware("http")
async def tenant_context(request: Request, call_next):
    # Multi-tenancy hook: accept org header and expose in request.state (single-tenant default)
    request.state.org_id = request.headers.get("X-Org-Id") or os.getenv("AML_DEFAULT_ORG", "default")
    response = await call_next(request)
    response.headers["X-Org-Id"] = str(request.state.org_id)
    return response

@app.on_event("startup")
def _startup():
    issues = validate_runtime_security()
    if issues and os.getenv("AML_STRICT_SECURITY", "0") == "1":
        raise RuntimeError("; ".join(issues))
    init_db()

app.add_route("/metrics", metrics_endpoint)
for r in (health, auth, transactions, alerts, investigations, evidence, jobs,
          dashboard, scans, edd, str_tracking, intelligence, rules, exports):
    app.include_router(r.router)

STATIC = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")

@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")
