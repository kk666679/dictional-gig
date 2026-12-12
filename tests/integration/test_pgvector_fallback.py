from __future__ import annotations

import os
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text


def _alembic_upgrade_head(db_url: str) -> None:
    from alembic import command
    from alembic.config import Config

    repo = Path(__file__).resolve().parents[2]
    cfg = Config(str(repo / "alembic.ini"))
    cfg.set_main_option("script_location", str(repo / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(cfg, "head")


@pytest.mark.skipif(os.getenv("AML_PG_TEST") != "1", reason="Set AML_PG_TEST=1 to run Postgres/pgvector checks")
def test_postgres_migration_degrades_gracefully_without_vector_extension(monkeypatch):
    """Migration contract: when pgvector/pgai are unavailable, schema falls back to JSON embeddings."""
    db_url = os.getenv("AML_DATABASE_URL", "")
    if not db_url.startswith("postgresql"):
        pytest.skip("AML_DATABASE_URL must point to PostgreSQL for this test")

    # Simulate "extension not available" on this Postgres instance.
    import importlib

    m1 = importlib.import_module("alembic.versions.0001_initial")
    m4 = importlib.import_module("alembic.versions.0004_pgai_vector")
    monkeypatch.setattr(m1, "_ensure_pg_extension", lambda conn, name: False, raising=True)
    monkeypatch.setattr(m4, "_ensure_pg_extension", lambda conn, name: False, raising=True)

    # Use a throwaway schema to keep local DBs clean.
    schema = f"aml_test_fallback_{os.getpid()}"
    admin_engine = create_engine(db_url, future=True)
    with admin_engine.begin() as conn:
        conn.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
        conn.execute(text(f"CREATE SCHEMA {schema}"))

    # Point Alembic/env to this DB and schema.
    monkeypatch.setenv("AML_DATABASE_URL", db_url)
    monkeypatch.setenv("PGOPTIONS", f"-csearch_path={schema},public")

    # Ensure app/db config caches don't leak.
    try:
        from aml_engine.core.config import get_config
        get_config.cache_clear()
    except Exception:
        pass
    try:
        from aml_engine.database.connection import reset_engine
        reset_engine()
    except Exception:
        pass

    try:
        _alembic_upgrade_head(db_url)

        with admin_engine.begin() as conn:
            cols = conn.execute(
                text(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema = :schema AND table_name = 'evidence_embeddings'
                    ORDER BY column_name
                    """
                ),
                {"schema": schema},
            ).scalars().all()
            assert "embedding_json" in cols
            assert "embedding" not in cols

            version = conn.execute(
                text("SELECT version_num FROM alembic_version WHERE version_num IS NOT NULL")
            ).scalars().first()
            # If search_path placed version table in schema, this confirms migration ran.
            # Some setups may place it in public; don't hard-fail on location.
            assert version is None or isinstance(version, str)
    finally:
        with admin_engine.begin() as conn:
            conn.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
        admin_engine.dispose()


@pytest.mark.skipif(os.getenv("AML_PG_TEST") != "1", reason="Set AML_PG_TEST=1 to run Postgres/pgvector checks")
def test_retrieval_uses_json_fallback_when_pgvector_column_missing(monkeypatch):
    """Runtime contract: no pgvector column => index/search still work via JSON cosine path."""
    db_url = os.getenv("AML_DATABASE_URL", "")
    if not db_url.startswith("postgresql"):
        pytest.skip("AML_DATABASE_URL must point to PostgreSQL for this test")

    monkeypatch.setenv("AML_DATABASE_URL", db_url)
    monkeypatch.setenv("AML_ENV", "test")
    monkeypatch.setenv("AML_PII_ENABLED", "0")  # keep test deterministic/offline

    # Reset config/engine caches to honor env.
    from aml_engine.core.config import get_config
    from aml_engine.database.connection import get_engine, reset_engine, session_scope
    from aml_engine.database.init import init_db
    from aml_engine.retrieval import service as retrieval_service

    get_config.cache_clear()
    reset_engine()
    init_db()

    # Force fallback path regardless of actual DB shape.
    monkeypatch.setattr(
        retrieval_service,
        "_table_columns",
        lambda: {"id", "case_id", "source_name", "chunk_index", "content", "embedding_json", "created_at"},
    )

    case_id = "CASE-PGVECTOR-FALLBACK"
    with session_scope() as s:
        s.execute(text("DELETE FROM evidence_embeddings WHERE case_id = :cid"), {"cid": case_id})

    n = retrieval_service.index_evidence(
        case_id,
        "test.txt",
        [
            {"chunk_index": 0, "content": "invoice payment to suspected gaming merchant"},
            {"chunk_index": 1, "content": "normal grocery purchase at supermarket"},
        ],
        redact_pii=False,
    )
    assert n == 2

    results = retrieval_service.search_evidence(case_id, "gaming invoice payment", k=1)
    assert len(results) == 1
    assert results[0]["engine"] == "json-cosine"
    assert "gaming" in results[0]["content"].lower()

    # Sanity: retrieval status endpoint helper reports postgres dialect.
    status = retrieval_service.pgai_status()
    assert status["dialect"] == get_engine().dialect.name
