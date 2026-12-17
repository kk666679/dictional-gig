from alembic import op
import sqlalchemy as sa

# Keep legacy revision id but fix dependency chain (0001_initial is the base).
revision = "0002"
down_revision = "0001_initial"


def _has_column(insp, table: str, column: str) -> bool:
    return column in {c["name"] for c in insp.get_columns(table)}


def _has_index(insp, table: str, name: str) -> bool:
    return name in {i["name"] for i in insp.get_indexes(table)}


def upgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)
    table = "detection_findings"
    if table not in set(insp.get_table_names()):
        return

    if not _has_column(insp, table, "triage_status"):
        op.add_column(table, sa.Column("triage_status", sa.String(), server_default="NEW"))
    if not _has_column(insp, table, "triage_by"):
        op.add_column(table, sa.Column("triage_by", sa.String(), nullable=True))
    if not _has_column(insp, table, "triage_at"):
        op.add_column(table, sa.Column("triage_at", sa.DateTime(), nullable=True))
    if not _has_column(insp, table, "triage_reason"):
        op.add_column(table, sa.Column("triage_reason", sa.Text(), nullable=True))

    insp = sa.inspect(bind)
    if not _has_index(insp, table, "ix_findings_triage"):
        op.create_index("ix_findings_triage", table, ["triage_status"])


def downgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)
    table = "detection_findings"
    if table not in set(insp.get_table_names()):
        return
    if _has_index(insp, table, "ix_findings_triage"):
        op.drop_index("ix_findings_triage", table_name=table)
    insp = sa.inspect(bind)
    for c in ("triage_reason", "triage_at", "triage_by", "triage_status"):
        if _has_column(insp, table, c):
            op.drop_column(table, c)
            insp = sa.inspect(bind)
