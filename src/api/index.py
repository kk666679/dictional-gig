"""Vercel Python serverless entrypoint for the AML FastAPI app.

Deployed with @vercel/python. Uses /tmp SQLite on Vercel by default and
seeds demo data on first cold start so the dashboard is usable.
Set AML_DATABASE_URL to a managed Postgres database for persistence.
"""

from __future__ import annotations

import os
import sys
import threading
from pathlib import Path

_HERE = Path(__file__).resolve()
ROOT = _HERE.parents[1]
# Support both <repo>/api/index.py and <repo>/src/api/index.py layouts.
if not (ROOT / "src" / "aml_engine").exists() and (ROOT.parent / "src" / "aml_engine").exists():
    ROOT = ROOT.parent

os.environ.setdefault("AML_CONFIG_DIR", str(ROOT / "src" / "configs"))
os.environ.setdefault("AML_MINIMAX_H3_REPO_PATH", str(ROOT / "MiniMax-H3"))

# Make `src/` and the repo root importable (aml_engine package + scripts/).
for p in (ROOT / "src", ROOT):
    sp = str(p)
    if sp not in sys.path:
        sys.path.insert(0, sp)

from aml_engine.api.main import app as fastapi_app  # noqa: E402

_init_lock = threading.Lock()
_initialized = False


def _bootstrap() -> None:
    """Idempotent startup for serverless cold starts."""
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        # Ensure writable dirs for Vercel's ephemeral filesystem.
        os.makedirs("/tmp", exist_ok=True)
        os.makedirs("/tmp/reports", exist_ok=True)

        from aml_engine.core.config import get_config
        from aml_engine.database.init import init_db
        from aml_engine.database.connection import session_scope
        from aml_engine.database.models import CompanyModel
        from scripts.seed import main as seed_main
        from scripts.run_pipeline import main as run_pipeline

        cfg = get_config()
        os.makedirs(cfg.reporting.output_dir, exist_ok=True)
        init_db()

        # Seed only when the DB is empty (safe for persistent Postgres too).
        with session_scope() as s:
            has_data = s.query(CompanyModel).first() is not None
        if not has_data:
            seed_main()
            run_pipeline(seed_if_empty=False)

        _initialized = True


# Vercel inspects the module for an `app` variable (ASGI/WSGI callable).
class _App:
    def __init__(self, asgi_app):
        self._asgi = asgi_app

    async def __call__(self, scope, receive, send):
        if scope["type"] in ("http", "lifespan"):
            _bootstrap()
        await self._asgi(scope, receive, send)


app = _App(fastapi_app)