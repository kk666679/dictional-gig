from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select

from aml_engine.database.connection import session_scope
from aml_engine.database.models import AuditLogModel, InvestigationCaseModel


@dataclass
class CaseRecord:
    case_id: str
    entity_id: str
    status: str
    notes: str


class CaseManager:
    """Case lifecycle with mandatory audit logging."""

    def create(self, case_id: str, entity_id: str, actor: str = "system", notes: str = "") -> CaseRecord:
        with session_scope() as s:
            existing = s.get(InvestigationCaseModel, case_id)
            if existing:
                return CaseRecord(existing.case_id, existing.entity_id, existing.status, existing.notes)
            c = InvestigationCaseModel(case_id=case_id, entity_id=entity_id, status="OPEN", notes=notes)
            s.add(c)
            s.add(AuditLogModel(case_id=case_id, action="CASE_CREATED", actor=actor, detail={"entity_id": entity_id}))
        return CaseRecord(case_id, entity_id, "OPEN", notes)

    def add_notes(self, case_id: str, note: str, actor: str) -> CaseRecord:
        with session_scope() as s:
            c = s.get(InvestigationCaseModel, case_id)
            if not c:
                raise ValueError("case not found")
            stamp = datetime.now(timezone.utc).isoformat()
            c.notes = (c.notes + "\n" if c.notes else "") + f"[{stamp}] {actor}: {note}"
            c.updated_at = datetime.now(timezone.utc)
            s.add(AuditLogModel(case_id=case_id, action="NOTE_ADDED", actor=actor, detail={"note": note[:500]}))
            return CaseRecord(c.case_id, c.entity_id, c.status, c.notes)

    def close(self, case_id: str, actor: str, decision: str, reason: str = "") -> CaseRecord:
        with session_scope() as s:
            c = s.get(InvestigationCaseModel, case_id)
            if not c:
                raise ValueError("case not found")
            c.status = "CLOSED"
            c.updated_at = datetime.now(timezone.utc)
            s.add(AuditLogModel(case_id=case_id, action="CASE_CLOSED", actor=actor, detail={"decision": decision, "reason": reason}))
            return CaseRecord(c.case_id, c.entity_id, c.status, c.notes)

    def get(self, case_id: str) -> CaseRecord | None:
        with session_scope() as s:
            c = s.get(InvestigationCaseModel, case_id)
            if not c:
                return None
            return CaseRecord(c.case_id, c.entity_id, c.status, c.notes)

    def list(self, status: str | None = None) -> list[CaseRecord]:
        with session_scope() as s:
            stmt = select(InvestigationCaseModel)
            if status:
                stmt = stmt.where(InvestigationCaseModel.status == status)
            rows = s.scalars(stmt.order_by(InvestigationCaseModel.created_at.desc())).all()
            return [CaseRecord(r.case_id, r.entity_id, r.status, r.notes) for r in rows]
