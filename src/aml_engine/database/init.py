from sqlalchemy import inspect, text

from aml_engine.database.connection import get_engine
from aml_engine.database.models import Base
from aml_engine.security import models as _security_models  # noqa: F401 ensure table registration
from aml_engine.database import models_advanced as _advanced_models  # noqa: F401
from aml_engine.database import vector_models as _vector_models  # noqa: F401
from aml_engine.database import models_agent as _agent_models  # noqa: F401



def _ensure_sqlite_columns(engine) -> None:
    """Lightweight forward-compat for dev SQLite DBs (no Alembic required)."""
    if engine.dialect.name != "sqlite":
        return
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    stmts: list[str] = []

    if "detection_findings" in tables:
        cols = {c["name"] for c in insp.get_columns("detection_findings")}
        if "triage_status" not in cols:
            stmts.append("ALTER TABLE detection_findings ADD COLUMN triage_status VARCHAR(32) DEFAULT 'NEW'")
        if "triage_by" not in cols:
            stmts.append("ALTER TABLE detection_findings ADD COLUMN triage_by VARCHAR(128)")
        if "triage_at" not in cols:
            stmts.append("ALTER TABLE detection_findings ADD COLUMN triage_at DATETIME")
        if "triage_reason" not in cols:
            stmts.append("ALTER TABLE detection_findings ADD COLUMN triage_reason TEXT")

    if "users" in tables:
        cols = {c["name"] for c in insp.get_columns("users")}
        if "email" not in cols:
            stmts.append("ALTER TABLE users ADD COLUMN email VARCHAR(255) DEFAULT ''")
        if "display_name" not in cols:
            stmts.append("ALTER TABLE users ADD COLUMN display_name VARCHAR(255) DEFAULT ''")
        if "theme_preference" not in cols:
            stmts.append("ALTER TABLE users ADD COLUMN theme_preference VARCHAR(32) DEFAULT 'system'")

    if "companies" in tables:
        cols = {c["name"] for c in insp.get_columns("companies")}
        if "mcc" not in cols:
            stmts.append("ALTER TABLE companies ADD COLUMN mcc VARCHAR(8)")

    if "transactions" in tables:
        cols = {c["name"] for c in insp.get_columns("transactions")}
        additions = {
            "mcc": "VARCHAR(8)",
            "location": "VARCHAR(128)",
            "location_country": "VARCHAR(8)",
            "category_median_ticket": "NUMERIC(18, 2)",
            "related_party": "BOOLEAN DEFAULT 0",
            "arm_length": "BOOLEAN DEFAULT 1",
        }
        for col, definition in additions.items():
            if col not in cols:
                stmts.append(f"ALTER TABLE transactions ADD COLUMN {col} {definition}")

    if "str_filings" in tables:
        cols = {c["name"] for c in insp.get_columns("str_filings")}
        if "jurisdiction" not in cols:
            stmts.append("ALTER TABLE str_filings ADD COLUMN jurisdiction VARCHAR(16)")
        if "predicate_references" not in cols:
            stmts.append("ALTER TABLE str_filings ADD COLUMN predicate_references JSON DEFAULT '[]'")
        if "evidence_ids" not in cols:
            stmts.append("ALTER TABLE str_filings ADD COLUMN evidence_ids JSON DEFAULT '[]'")

    if not stmts:
        return
    with engine.begin() as conn:
        for stmt in stmts:
            conn.execute(text(stmt))


def init_db() -> None:
    engine = get_engine()
    if engine.dialect.name == "sqlite":
        with engine.begin() as conn:
            conn.execute(text("PRAGMA journal_mode=WAL"))
            conn.execute(text("PRAGMA busy_timeout=30000"))
            conn.execute(text("PRAGMA synchronous=NORMAL"))
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns(engine)
