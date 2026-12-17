"""Enterprise governance, lineage, workflow, and enrichment schema.

Revision ID: 0007_enterprise_governance
Revises: 0006_evaluation_runs
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0007_enterprise_governance"
down_revision = "0006_evaluation_runs"
branch_labels = None
depends_on = None


def _inspector():
    return sa.inspect(op.get_bind())


def _table_exists(name: str) -> bool:
    return name in _inspector().get_table_names()


def _column_exists(table: str, column: str) -> bool:
    return any(item["name"] == column for item in _inspector().get_columns(table))


def _index_exists(table: str, index: str) -> bool:
    return any(item["name"] == index for item in _inspector().get_indexes(table))


def _create_index(table: str, name: str, columns: list[str]) -> None:
    if _table_exists(table) and not _index_exists(table, name):
        op.create_index(name, table, columns)


def _add_column(table: str, column: sa.Column) -> None:
    if _table_exists(table) and not _column_exists(table, column.name):
        op.add_column(table, column)


def upgrade() -> None:
    _add_column("companies", sa.Column("mcc", sa.String(length=8), nullable=True))
    _add_column("transactions", sa.Column("mcc", sa.String(length=8), nullable=True))
    _add_column("transactions", sa.Column("location", sa.String(length=128), nullable=True))
    _add_column("transactions", sa.Column("location_country", sa.String(length=8), nullable=True))
    _add_column("transactions", sa.Column("category_median_ticket", sa.Numeric(18, 2), nullable=True))
    _add_column(
        "transactions",
        sa.Column("related_party", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    _add_column(
        "transactions",
        sa.Column("arm_length", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    _add_column("str_filings", sa.Column("jurisdiction", sa.String(length=16), nullable=True))
    _add_column(
        "str_filings",
        sa.Column("predicate_references", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
    )
    _add_column(
        "str_filings",
        sa.Column("evidence_ids", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
    )

    if not _table_exists("compliance_stage_transitions"):
        op.create_table(
            "compliance_stage_transitions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("org_id", sa.String(length=64), nullable=False, server_default="default"),
            sa.Column("entity_id", sa.String(length=64), nullable=False),
            sa.Column("previous_stage", sa.String(length=32), nullable=False),
            sa.Column("new_stage", sa.String(length=32), nullable=False),
            sa.Column("rationale", sa.Text(), nullable=False),
            sa.Column("evidence_ids", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
            sa.Column("corroboration_reference", sa.String(length=255), nullable=True),
            sa.Column("str_reference", sa.String(length=128), nullable=True),
            sa.Column("case_id", sa.String(length=64), nullable=True),
            sa.Column("legal_or_policy_basis", sa.String(length=255), nullable=True),
            sa.Column("actor", sa.String(length=128), nullable=False),
            sa.Column("idempotency_key", sa.String(length=128), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        )
    for column, name in (
        ("org_id", "ix_compliance_stage_transitions_org_id"),
        ("entity_id", "ix_compliance_stage_transitions_entity_id"),
        ("new_stage", "ix_compliance_stage_transitions_new_stage"),
    ):
        _create_index("compliance_stage_transitions", name, [column])

    if not _table_exists("screening_hits"):
        op.create_table(
            "screening_hits",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("org_id", sa.String(length=64), nullable=False, server_default="default"),
            sa.Column("entity_id", sa.String(length=64), nullable=False),
            sa.Column("category", sa.String(length=32), nullable=False),
            sa.Column("source", sa.String(length=128), nullable=False),
            sa.Column("match_name", sa.String(length=255), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN"),
            sa.Column("cleared_by", sa.String(length=128), nullable=True),
            sa.Column("cleared_at", sa.DateTime(), nullable=True),
            sa.Column("clearance_rationale", sa.Text(), nullable=True),
            sa.Column("supporting_evidence_ids", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
            sa.Column("metadata_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
            sa.Column("received_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        )
    for column, name in (
        ("org_id", "ix_screening_hits_org_id"),
        ("entity_id", "ix_screening_hits_entity_id"),
        ("category", "ix_screening_hits_category"),
    ):
        _create_index("screening_hits", name, [column])

    if not _table_exists("source_of_funds"):
        op.create_table(
            "source_of_funds",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("org_id", sa.String(length=64), nullable=False, server_default="default"),
            sa.Column("entity_id", sa.String(length=64), nullable=False),
            sa.Column("verification_status", sa.String(length=32), nullable=False, server_default="UNVERIFIED"),
            sa.Column("explanation", sa.Text(), nullable=False, server_default=""),
            sa.Column("evidence_ids", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
            sa.Column("verified_by", sa.String(length=128), nullable=True),
            sa.Column("verified_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        )
    for column, name in (
        ("org_id", "ix_source_of_funds_org_id"),
        ("entity_id", "ix_source_of_funds_entity_id"),
    ):
        _create_index("source_of_funds", name, [column])

    if not _table_exists("device_linkages"):
        op.create_table(
            "device_linkages",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("org_id", sa.String(length=64), nullable=False, server_default="default"),
            sa.Column("entity_id", sa.String(length=64), nullable=False),
            sa.Column("device_fingerprint", sa.String(length=255), nullable=False),
            sa.Column("link_type", sa.String(length=32), nullable=False, server_default="SHARED_DEVICE"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0"),
            sa.Column("evidence_ids", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
            sa.Column("observed_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        )
    for column, name in (
        ("org_id", "ix_device_linkages_org_id"),
        ("entity_id", "ix_device_linkages_entity_id"),
    ):
        _create_index("device_linkages", name, [column])

    if not _table_exists("mcp_workflows"):
        op.create_table(
            "mcp_workflows",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("org_id", sa.String(length=64), nullable=False, server_default="default"),
            sa.Column("workflow_type", sa.String(length=64), nullable=False),
            sa.Column("owner", sa.String(length=128), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="RUNNING"),
            sa.Column("state", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
            sa.Column("checkpoints", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
            sa.Column("last_error", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        )
    for column, name in (
        ("org_id", "ix_mcp_workflows_org_id"),
        ("workflow_type", "ix_mcp_workflows_workflow_type"),
        ("status", "ix_mcp_workflows_status"),
    ):
        _create_index("mcp_workflows", name, [column])

    if not _table_exists("governance_decisions"):
        op.create_table(
            "governance_decisions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("org_id", sa.String(length=64), nullable=False, server_default="default"),
            sa.Column("subject_type", sa.String(length=32), nullable=False),
            sa.Column("subject_id", sa.String(length=128), nullable=False),
            sa.Column("proposed_action", sa.String(length=255), nullable=False),
            sa.Column("rationale", sa.Text(), nullable=False),
            sa.Column("evidence_ids", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
            sa.Column("policy_version", sa.String(length=64), nullable=False, server_default="v1"),
            sa.Column("model_version", sa.String(length=64), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
            sa.Column("requested_by", sa.String(length=128), nullable=False),
            sa.Column("reviewed_by", sa.String(length=128), nullable=True),
            sa.Column("review_rationale", sa.Text(), nullable=True),
            sa.Column("requested_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("reviewed_at", sa.DateTime(), nullable=True),
        )
    for column, name in (
        ("org_id", "ix_governance_decisions_org_id"),
        ("subject_type", "ix_governance_decisions_subject_type"),
        ("subject_id", "ix_governance_decisions_subject_id"),
        ("status", "ix_governance_decisions_status"),
    ):
        _create_index("governance_decisions", name, [column])

    if not _table_exists("evidence_lineage"):
        op.create_table(
            "evidence_lineage",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("org_id", sa.String(length=64), nullable=False, server_default="default"),
            sa.Column("decision_id", sa.Integer(), nullable=True),
            sa.Column("result_type", sa.String(length=64), nullable=False),
            sa.Column("result_id", sa.String(length=128), nullable=False),
            sa.Column("source_type", sa.String(length=64), nullable=False),
            sa.Column("source_id", sa.String(length=128), nullable=False),
            sa.Column("source_timestamp", sa.DateTime(), nullable=True),
            sa.Column("transformation", sa.String(length=255), nullable=False, server_default="direct"),
            sa.Column("policy_version", sa.String(length=64), nullable=False, server_default="v1"),
            sa.Column("model_version", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        )
    for column, name in (
        ("org_id", "ix_evidence_lineage_org_id"),
        ("decision_id", "ix_evidence_lineage_decision_id"),
        ("result_type", "ix_evidence_lineage_result_type"),
        ("result_id", "ix_evidence_lineage_result_id"),
    ):
        _create_index("evidence_lineage", name, [column])


def downgrade() -> None:
    raise RuntimeError("Revision 0007 is append-only and cannot be downgraded without data loss.")
