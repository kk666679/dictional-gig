from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from aml_engine.core.config import get_config
from aml_engine.security.auth import require_role

router = APIRouter(prefix="/exports", tags=["exports"])


@router.get("/audit")
def export_audit(user: dict = Depends(require_role("admin", "compliance_officer"))):
    # lightweight export: dump audit logs as JSONL file
    from sqlalchemy import select
    from aml_engine.database.connection import session_scope
    from aml_engine.database.models import AuditLogModel
    cfg = get_config()
    out = Path(cfg.reporting.output_dir) / "audit_export.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with session_scope() as s:
        rows = s.scalars(select(AuditLogModel).order_by(AuditLogModel.id.asc())).all()
        with out.open("w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps({
                    "id": r.id, "case_id": r.case_id, "action": r.action, "actor": r.actor,
                    "detail": r.detail, "created_at": r.created_at.isoformat() if r.created_at else None
                }, default=str) + "\n")
    return FileResponse(out, filename=out.name)


@router.get("/case/{case_id}")
def export_case_bundle(case_id: str, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    cfg = get_config()
    p = Path(cfg.reporting.output_dir) / f"{case_id}.json"
    if not p.exists():
        return {"error": "case report not found"}
    return FileResponse(p, filename=p.name)
