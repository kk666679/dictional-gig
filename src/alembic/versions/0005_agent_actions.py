"""Agent action audit log (blueprint Layer 1/2).

Revision ID: 0005_agent_actions
Revises: 0004_pgai_vector
Create Date: 2026-12-10
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0005_agent_actions"
down_revision = "0004_pgai_vector"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "agent_action_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("org_id", sa.String(length=64), nullable=False, server_default="default"),
        sa.Column("correlation_id", sa.String(length=128), nullable=True),
        sa.Column("agent_role", sa.String(length=64), nullable=False),
        sa.Column("tool_name", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="ok"),
        sa.Column("input_summary", sa.JSON(), nullable=False),
        sa.Column("output_summary", sa.JSON(), nullable=False),
        sa.Column("evidence_refs", sa.JSON(), nullable=False),
        sa.Column("actor", sa.String(length=128), nullable=False, server_default="system"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_agent_action_logs_org_id", "agent_action_logs", ["org_id"])
    op.create_index("ix_agent_action_logs_correlation_id", "agent_action_logs", ["correlation_id"])
    op.create_index("ix_agent_action_logs_agent_role", "agent_action_logs", ["agent_role"])
    op.create_index("ix_agent_action_logs_tool_name", "agent_action_logs", ["tool_name"])


def downgrade() -> None:
    op.drop_index("ix_agent_action_logs_tool_name", table_name="agent_action_logs")
    op.drop_index("ix_agent_action_logs_agent_role", table_name="agent_action_logs")
    op.drop_index("ix_agent_action_logs_correlation_id", table_name="agent_action_logs")
    op.drop_index("ix_agent_action_logs_org_id", table_name="agent_action_logs")
    op.drop_table("agent_action_logs")
