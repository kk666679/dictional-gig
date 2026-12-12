"""Initial AML schema.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-09 00:00:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def _is_postgres() -> bool:
    bind = op.get_bind()
    return bind.dialect.name == "postgresql"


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
    try:
        conn.execute(sa.text(f'CREATE EXTENSION IF NOT EXISTS "{name}"'))
        return _pg_extension_installed(conn, name)
    except Exception:
        return False


def upgrade() -> None:
    vector_ok = False
    if _is_postgres():
        bind = op.get_bind()
        vector_ok = _ensure_pg_extension(bind, "vector")

    op.create_table(
        "companies",
        sa.Column("company_id", sa.String(length=64), primary_key=True),
        sa.Column("company_name", sa.String(length=255), nullable=False),
        sa.Column("registration_number", sa.String(length=64), nullable=True),
        sa.Column("business_type", sa.String(length=64), nullable=True),
        sa.Column("merchant_id", sa.String(length=64), nullable=True),
        sa.Column("risk_status", sa.String(length=32), nullable=False, server_default="UNASSESSED"),
        sa.Column("suspected_gambling_link", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("owner_id", sa.String(length=64), nullable=True),
    )

    op.create_table(
        "transactions",
        sa.Column("transaction_id", sa.String(length=64), primary_key=True),
        sa.Column("source_account", sa.String(length=64), nullable=False),
        sa.Column("destination_account", sa.String(length=64), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="MYR"),
        sa.Column("transaction_time", sa.DateTime(), nullable=False),
        sa.Column("payment_channel", sa.String(length=64), nullable=False),
        sa.Column("transaction_reference", sa.String(length=128), nullable=True),
        sa.Column("merchant_id", sa.String(length=64), nullable=True),
        sa.Column("transaction_purpose", sa.String(length=128), nullable=True),
    )
    op.create_index("ix_transactions_source_account", "transactions", ["source_account"])
    op.create_index("ix_transactions_destination_account", "transactions", ["destination_account"])
    op.create_index("ix_transactions_transaction_time", "transactions", ["transaction_time"])

    op.create_table(
        "detection_findings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("rule_id", sa.String(length=32), nullable=False),
        sa.Column("transaction_id", sa.String(length=64), nullable=True),
        sa.Column("entity_id", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("triage_status", sa.String(length=32), nullable=False, server_default="NEW"),
        sa.Column("triage_by", sa.String(length=128), nullable=True),
        sa.Column("triage_at", sa.DateTime(), nullable=True),
        sa.Column("triage_reason", sa.Text(), nullable=True),
    )
    op.create_index("ix_detection_findings_rule_id", "detection_findings", ["rule_id"])
    op.create_index("ix_detection_findings_transaction_id", "detection_findings", ["transaction_id"])
    op.create_index("ix_detection_findings_entity_id", "detection_findings", ["entity_id"])
    op.create_index("ix_detection_findings_status", "detection_findings", ["status"])
    op.create_index("ix_detection_findings_triage_status", "detection_findings", ["triage_status"])

    op.create_table(
        "risk_assessments",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("entity_id", sa.String(length=64), nullable=False),
        sa.Column("score", sa.Numeric(6, 4), nullable=False),
        sa.Column("classification", sa.String(length=32), nullable=False),
        sa.Column("explanation", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_risk_assessments_entity_id", "risk_assessments", ["entity_id"])

    op.create_table(
        "investigation_cases",
        sa.Column("case_id", sa.String(length=64), primary_key=True),
        sa.Column("entity_id", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_investigation_cases_entity_id", "investigation_cases", ["entity_id"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("case_id", sa.String(length=64), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("actor", sa.String(length=128), nullable=False, server_default="system"),
        sa.Column("detail", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_audit_logs_case_id", "audit_logs", ["case_id"])

    op.create_table(
        "users",
        sa.Column("username", sa.String(length=128), primary_key=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("roles", sa.String(length=255), nullable=False, server_default="analyst"),
    )

    if _is_postgres() and vector_ok:
        op.execute(
            """
            CREATE TABLE evidence_embeddings (
                id SERIAL PRIMARY KEY,
                case_id VARCHAR(64) NOT NULL,
                source_name VARCHAR(255) NOT NULL,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                embedding vector(384) NOT NULL,
                created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW()
            )
            """
        )
        op.create_index("ix_evidence_embeddings_case_id", "evidence_embeddings", ["case_id"])
    else:
        op.create_table(
            "evidence_embeddings",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("case_id", sa.String(length=64), nullable=False),
            sa.Column("source_name", sa.String(length=255), nullable=False),
            sa.Column("chunk_index", sa.Integer(), nullable=False),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("embedding_json", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_evidence_embeddings_case_id", "evidence_embeddings", ["case_id"])


def downgrade() -> None:
    op.drop_table("evidence_embeddings")
    op.drop_table("users")
    op.drop_index("ix_audit_logs_case_id", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index("ix_investigation_cases_entity_id", table_name="investigation_cases")
    op.drop_table("investigation_cases")
    op.drop_index("ix_risk_assessments_entity_id", table_name="risk_assessments")
    op.drop_table("risk_assessments")
    op.drop_index("ix_detection_findings_triage_status", table_name="detection_findings")
    op.drop_index("ix_detection_findings_status", table_name="detection_findings")
    op.drop_index("ix_detection_findings_entity_id", table_name="detection_findings")
    op.drop_index("ix_detection_findings_transaction_id", table_name="detection_findings")
    op.drop_index("ix_detection_findings_rule_id", table_name="detection_findings")
    op.drop_table("detection_findings")
    op.drop_index("ix_transactions_transaction_time", table_name="transactions")
    op.drop_index("ix_transactions_destination_account", table_name="transactions")
    op.drop_index("ix_transactions_source_account", table_name="transactions")
    op.drop_table("transactions")
    op.drop_table("companies")
