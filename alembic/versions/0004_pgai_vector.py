"""PGAI/vector readiness for evidence embeddings.

Revision ID: 0004_pgai_vector
Revises: 0003
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0004_pgai_vector"
down_revision = "0003"
branch_labels = None
depends_on = None

EMBED_DIM = 384


def _is_postgres() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def _has_column(insp, table: str, column: str) -> bool:
    return any(c["name"] == column for c in insp.get_columns(table))


def _has_index(insp, table: str, name: str) -> bool:
    return any(i["name"] == name for i in insp.get_indexes(table))


def _table_exists(insp, table: str) -> bool:
    return table in set(insp.get_table_names())


def _pg_extension_available(conn, name: str) -> bool:
    row = conn.execute(
        sa.text("SELECT 1 FROM pg_available_extensions WHERE name = :name"),
        {"name": name},
    ).fetchone()
    return row is not None


def _pg_extension_installed(conn, name: str) -> bool:
    row = conn.execute(
        sa.text("SELECT 1 FROM pg_extension WHERE extname = :name"),
        {"name": name},
    ).fetchone()
    return row is not None


def _ensure_pg_extension(conn, name: str) -> bool:
    if _pg_extension_installed(conn, name):
        return True
    if not _pg_extension_available(conn, name):
        return False
    # CREATE EXTENSION may require privileges; fail soft so migration remains portable.
    try:
        conn.execute(sa.text(f'CREATE EXTENSION IF NOT EXISTS "{name}"'))
        return _pg_extension_installed(conn, name)
    except Exception:
        return False


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    if not _is_postgres():
        # SQLite/dev: keep JSON embedding column; ensure table exists for fresh DBs.
        if not _table_exists(insp, "evidence_embeddings"):
            op.create_table(
                "evidence_embeddings",
                sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
                sa.Column("case_id", sa.String(length=64), nullable=False),
                sa.Column("source_name", sa.String(length=255), nullable=False),
                sa.Column("chunk_index", sa.Integer(), nullable=False, server_default="0"),
                sa.Column("content", sa.Text(), nullable=False),
                sa.Column("embedding_json", sa.JSON(), nullable=False),
                sa.Column("created_at", sa.DateTime(), nullable=False),
            )
            op.create_index("ix_evidence_embeddings_case_id", "evidence_embeddings", ["case_id"])
        return

    # Postgres: ensure extensions.
    vector_ok = _ensure_pg_extension(bind, "vector")
    ai_ok = _ensure_pg_extension(bind, "ai") or _ensure_pg_extension(bind, "pgai")

    # Ensure table exists (fresh DB safety if prior migration path differs).
    insp = sa.inspect(bind)
    if not _table_exists(insp, "evidence_embeddings"):
        if vector_ok:
            op.execute(
                f"""
                CREATE TABLE evidence_embeddings (
                    id SERIAL PRIMARY KEY,
                    case_id VARCHAR(64) NOT NULL,
                    source_name VARCHAR(255) NOT NULL,
                    chunk_index INTEGER NOT NULL DEFAULT 0,
                    content TEXT NOT NULL,
                    embedding vector({EMBED_DIM}) NULL,
                    embedding_json JSONB NULL,
                    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW()
                )
                """
            )
        else:
            op.create_table(
                "evidence_embeddings",
                sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
                sa.Column("case_id", sa.String(length=64), nullable=False),
                sa.Column("source_name", sa.String(length=255), nullable=False),
                sa.Column("chunk_index", sa.Integer(), nullable=False, server_default="0"),
                sa.Column("content", sa.Text(), nullable=False),
                sa.Column("embedding_json", sa.JSON(), nullable=True),
                sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
            )
        op.create_index("ix_evidence_embeddings_case_id", "evidence_embeddings", ["case_id"])
        insp = sa.inspect(bind)

    # Add JSON mirror column on Postgres if missing (used by app fallback and portability).
    if not _has_column(insp, "evidence_embeddings", "embedding_json"):
        op.add_column("evidence_embeddings", sa.Column("embedding_json", sa.JSON(), nullable=True))
        insp = sa.inspect(bind)

    # Add/ensure pgvector column when extension is available.
    if vector_ok and not _has_column(insp, "evidence_embeddings", "embedding"):
        op.execute(sa.text(f"ALTER TABLE evidence_embeddings ADD COLUMN embedding vector({EMBED_DIM})"))
        insp = sa.inspect(bind)

    # Backfill vector column from JSON when possible.
    if vector_ok and _has_column(insp, "evidence_embeddings", "embedding") and _has_column(insp, "evidence_embeddings", "embedding_json"):
        op.execute(
            sa.text(
                """
                UPDATE evidence_embeddings
                SET embedding = CASE
                    WHEN embedding_json IS NULL THEN NULL
                    WHEN jsonb_typeof(embedding_json::jsonb) = 'array' THEN embedding_json::text::vector
                    ELSE NULL
                END
                WHERE embedding IS NULL AND embedding_json IS NOT NULL
                """
            )
        )

    # ANN index for cosine search (safe when vector exists).
    insp = sa.inspect(bind)
    if vector_ok and _has_column(insp, "evidence_embeddings", "embedding") and not _has_index(insp, "evidence_embeddings", "ix_evidence_embeddings_embedding_ivfflat"):
        try:
            op.execute(
                sa.text(
                    "CREATE INDEX ix_evidence_embeddings_embedding_ivfflat "
                    "ON evidence_embeddings USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
                )
            )
        except Exception:
            # Index creation can fail on some managed Postgres configs; table remains functional.
            pass

    # Optional pgai view (only when ai/pgai extension is actually installed).
    if ai_ok:
        try:
            op.execute(
                sa.text(
                    """
                    CREATE OR REPLACE VIEW evidence_embeddings_ai_status AS
                    SELECT
                        COUNT(*)::bigint AS row_count,
                        COUNT(*) FILTER (WHERE embedding IS NOT NULL)::bigint AS vector_rows,
                        COUNT(*) FILTER (WHERE embedding_json IS NOT NULL)::bigint AS json_rows
                    FROM evidence_embeddings
                    """
                )
            )
        except Exception:
            pass


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not _is_postgres():
        # no-op for sqlite
        return
    if _table_exists(insp, "evidence_embeddings") and _has_index(insp, "evidence_embeddings", "ix_evidence_embeddings_embedding_ivfflat"):
        try:
            op.execute(sa.text("DROP INDEX IF EXISTS ix_evidence_embeddings_embedding_ivfflat"))
        except Exception:
            pass
    try:
        op.execute(sa.text("DROP VIEW IF EXISTS evidence_embeddings_ai_status"))
    except Exception:
        pass
