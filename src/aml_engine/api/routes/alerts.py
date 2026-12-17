from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from aml_engine.database.connection import session_scope
from aml_engine.database.models import AuditLogModel, CaseEvidenceItemModel, DetectionFindingModel, InvestigationCaseModel
from aml_engine.security.auth import require_role, require_user

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("")
def list_alerts(user: dict = Depends(require_user)):
    with session_scope() as s:
        rows = s.scalars(
            select(DetectionFindingModel).where(DetectionFindingModel.status == "REVIEW_REQUIRED")
        ).all()
        return [
            {
                "id": f.id,
                "rule_id": f.rule_id,
                "transaction_id": f.transaction_id,
                "entity_id": f.entity_id,
                "status": f.status,
                "evidence": f.evidence,
                "triage_status": getattr(f, "triage_status", "NEW"),
            }
            for f in rows
        ]


class TriageIn(BaseModel):
    status: str  # ACKNOWLEDGED | DISMISSED | ESCALATED
    reason: str = ""


class AlertUpdateIn(BaseModel):
    status: str | None = None
    triage_status: str | None = None
    reason: str = ""
    evidence_ids: list[int] = Field(default_factory=list)


@router.post("/{finding_id}/triage")
def triage(finding_id: int, body: TriageIn, user: dict = Depends(require_role("analyst", "compliance_officer", "admin"))):
    if body.status not in ("ACKNOWLEDGED", "DISMISSED", "ESCALATED"):
        raise HTTPException(status_code=400, detail="invalid status")
    with session_scope() as s:
        f = s.get(DetectionFindingModel, finding_id)
        if not f:
            raise HTTPException(status_code=404, detail="finding not found")
        f.triage_status = body.status
        f.triage_by = user["sub"]
        f.triage_at = datetime.now(timezone.utc)
        f.triage_reason = body.reason
        s.add(AuditLogModel(case_id=None, actor=user["sub"], action=f"TRIAGE_{body.status}",
                            detail={"finding_id": finding_id, "reason": body.reason, "entity_id": f.entity_id}))
        case_id = None
        if body.status == "ESCALATED" and f.entity_id:
            case_id = f"CASE-{f.entity_id}-{finding_id}"
            existing = s.get(InvestigationCaseModel, case_id)
            if not existing:
                s.add(InvestigationCaseModel(case_id=case_id, entity_id=f.entity_id, status="OPEN",
                                             notes=f"Escalated from finding {finding_id}: {body.reason}"))
                s.add(AuditLogModel(case_id=case_id, actor=user["sub"], action="CASE_CREATED",
                                    detail={"source": "triage_escalation", "finding_id": finding_id}))
        return {"ok": True, "status": body.status, "case_id": case_id}


@router.patch("/{finding_id}")
def update_alert(
    finding_id: int,
    body: AlertUpdateIn,
    user: dict = Depends(require_role("analyst", "compliance_officer", "admin")),
):
    reason = body.reason.strip()
    if not reason:
        raise HTTPException(status_code=400, detail="reason is required")
    if body.status not in (None, "REVIEW_REQUIRED", "CLOSED", "DISMISSED"):
        raise HTTPException(status_code=400, detail="invalid alert status")
    if body.triage_status not in (None, "NEW", "ACKNOWLEDGED", "ESCALATED", "DISMISSED", "CLOSED"):
        raise HTTPException(status_code=400, detail="invalid triage status")

    with session_scope() as s:
        finding = s.get(DetectionFindingModel, finding_id)
        if not finding:
            raise HTTPException(status_code=404, detail="finding not found")
        if body.status in {"CLOSED", "DISMISSED"} or body.triage_status in {"CLOSED", "DISMISSED"}:
            if not body.evidence_ids:
                raise HTTPException(status_code=409, detail="closure requires supporting evidence")
            evidence = s.scalars(
                select(CaseEvidenceItemModel).where(CaseEvidenceItemModel.id.in_(body.evidence_ids))
            ).all()
            if {row.id for row in evidence} != set(body.evidence_ids):
                raise HTTPException(status_code=404, detail="closure evidence not found")

        if body.status is not None:
            finding.status = body.status
        if body.triage_status is not None:
            finding.triage_status = body.triage_status
        finding.triage_by = user["sub"]
        finding.triage_at = datetime.now(timezone.utc)
        finding.triage_reason = reason
        s.add(finding)
        s.flush()
        s.add(AuditLogModel(
            actor=user["sub"],
            action="ALERT_UPDATED",
            detail={
                "finding_id": finding_id,
                "status": finding.status,
                "triage_status": finding.triage_status,
                "reason": reason,
                "evidence_ids": sorted(set(body.evidence_ids)),
            },
        ))
        s.flush()
        return {
            "id": finding.id,
            "rule_id": finding.rule_id,
            "transaction_id": finding.transaction_id,
            "entity_id": finding.entity_id,
            "status": finding.status,
            "triage_status": finding.triage_status,
            "evidence": finding.evidence,
        }
