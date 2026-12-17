"""Blueprint-aligned agent/tool action audit log (immutable append pattern).

Stores structured records of agentic/tool invocations for compliance:
what action was taken, by which role/agent, inputs/outputs summaries, and
evidence references — separate from human case audit logs when desired.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from aml_engine.database.models import Base, _utcnow


class AgentActionLogModel(Base):
    __tablename__ = "agent_action_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    org_id: Mapped[str] = mapped_column(String(64), default="default", index=True)
    correlation_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    agent_role: Mapped[str] = mapped_column(String(64), index=True)
    tool_name: Mapped[str] = mapped_column(String(128), index=True)
    status: Mapped[str] = mapped_column(String(32), default="ok")  # ok | error | blocked
    input_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    output_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    evidence_refs: Mapped[dict] = mapped_column(JSON, default=dict)
    actor: Mapped[str] = mapped_column(String(128), default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, server_default=func.now())
