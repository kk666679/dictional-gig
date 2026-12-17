from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select

from aml_engine.database.connection import session_scope
from aml_engine.database.models import AuditLogModel
from aml_engine.security.auth import require_role

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("")
def list_audit(case_id: str | None = None, limit: int = 200, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    limit = max(1, min(limit, 1000))
    with session_scope() as s:
        stmt = select(AuditLogModel).order_by(AuditLogModel.id.desc())
        if case_id:
            stmt = stmt.where(AuditLogModel.case_id == case_id)
        rows = list(s.scalars(stmt).all())[:limit]
        return [
            {
                "id": r.id,
                "case_id": r.case_id,
                "action": r.action,
                "actor": r.actor,
                "detail": r.detail,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
