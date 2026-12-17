from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from aml_engine.database.connection import session_scope
from aml_engine.database.models_advanced import STRFilingModel
from aml_engine.security.auth import require_role, require_user
from aml_engine.str_tracking.tracker import STRTracker

router = APIRouter(prefix="/api/str", tags=["str-tracking"])


class DraftIn(BaseModel):
    case_id: str
    narrative: str


class SubmitIn(BaseModel):
    regulator_ref: str
    notes: str = ""


class OutcomeIn(BaseModel):
    outcome: str  # PROSECUTED | CLOSED_NO_ACTION | UNDER_INVESTIGATION
    notes: str = ""


class DecisionIn(BaseModel):
    approved: bool
    reason: str = ""


@router.post("/draft")
def create_draft(body: DraftIn, user: dict = Depends(require_user)):
    with session_scope() as s:
        return STRTracker(s).draft(body.case_id, user["sub"], body.narrative)


@router.post("/{filing_id}/submit")
def submit(filing_id: int, body: SubmitIn, user: dict = Depends(require_role("admin", "compliance_officer"))):
    with session_scope() as s:
        try:
            return STRTracker(s).submit(filing_id, body.regulator_ref, user["sub"], body.notes)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))


@router.post("/{filing_id}/acknowledge")
def acknowledge(filing_id: int, user: dict = Depends(require_user)):
    with session_scope() as s:
        try:
            return STRTracker(s).acknowledge(filing_id, user["sub"])
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))


@router.post("/{filing_id}/decision")
def decision(filing_id: int, body: DecisionIn, user: dict = Depends(require_role("admin", "compliance_officer"))):
    """Record human reviewer decision (HITL gate). Audited; does not auto-submit externally."""
    with session_scope() as s:
        try:
            return STRTracker(s).record_decision(
                filing_id,
                approved=body.approved,
                by=user["sub"],
                reason=body.reason,
            )
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))


@router.post("/{filing_id}/outcome")
def outcome(filing_id: int, body: OutcomeIn, user: dict = Depends(require_role("admin", "compliance_officer"))):
    with session_scope() as s:
        try:
            return STRTracker(s).record_outcome(filing_id, body.outcome, body.notes, user["sub"])
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))


@router.get("/funnel")
def funnel(user: dict = Depends(require_user)):
    with session_scope() as s:
        return STRTracker(s).funnel()


@router.get("")
def list_filings(user: dict = Depends(require_user)):
    with session_scope() as s:
        rows = list(s.scalars(select(STRFilingModel)))
        return [{"id": r.id, "case_id": r.case_id, "status": r.status,
                 "regulator_ref": r.regulator_ref, "outcome": r.outcome}
                for r in rows]


@router.get("/drafts")
def list_drafts(
    status: str | None = None,
    case_id: str | None = None,
    page: int = 1,
    limit: int = 50,
    user: dict = Depends(require_role("admin", "compliance_officer", "analyst")),
):
    page = max(1, page)
    limit = max(1, min(200, limit))
    with session_scope() as s:
        stmt = select(STRFilingModel)
        if status:
            stmt = stmt.where(STRFilingModel.status == status.strip().upper())
        if case_id:
            stmt = stmt.where(STRFilingModel.case_id == case_id)
        rows = s.scalars(stmt.order_by(STRFilingModel.id.desc())).all()
        total = len(rows)
        rows = rows[(page - 1) * limit:page * limit]
        return {
            "items": [{
                "id": r.id,
                "case_id": r.case_id,
                "status": r.status,
                "narrative": r.narrative,
                "regulator_ref": r.regulator_ref,
                "outcome": r.outcome,
                "outcome_notes": r.outcome_notes,
                "jurisdiction": r.jurisdiction,
                "predicate_references": r.predicate_references or [],
                "evidence_ids": r.evidence_ids or [],
                "filed_by": r.filed_by,
                "filed_at": r.filed_at.isoformat() if r.filed_at else None,
            } for r in rows],
            "total": total,
        }
