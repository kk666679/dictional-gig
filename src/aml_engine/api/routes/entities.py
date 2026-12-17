from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select

from aml_engine.api.dependencies import tenant_scope
from aml_engine.database.connection import session_scope
from aml_engine.database.models import (
    AuditLogModel,
    CaseEvidenceItemModel,
    CompanyModel,
    InvestigationCaseModel,
    RiskAssessmentModel,
)
from aml_engine.database.models_advanced import (
    ComplianceTransitionModel,
    DeviceLinkageModel,
    EDDActionModel,
    ScreeningHitModel,
    SourceOfFundsModel,
    STRFilingModel,
)
from aml_engine.security.auth import require_role, require_user

router = APIRouter(prefix="/api/entities", tags=["entities"])


class ComplianceTransitionCreate(BaseModel):
    new_stage: str = Field(min_length=1, max_length=32)
    rationale: str = Field(min_length=1, max_length=5000)
    evidence_ids: list[int] = Field(default_factory=list)
    corroboration_reference: str | None = Field(default=None, max_length=255)
    str_reference: str | None = Field(default=None, max_length=128)
    case_id: str | None = Field(default=None, max_length=64)
    legal_or_policy_basis: str | None = Field(default=None, max_length=255)


class ScreeningClearCreate(BaseModel):
    rationale: str = Field(min_length=1, max_length=5000)
    supporting_evidence_ids: list[int] = Field(default_factory=list)


class SourceOfFundsVerifyCreate(BaseModel):
    verification_status: str = Field(min_length=1, max_length=32)
    evidence_ids: list[int] = Field(default_factory=list)
    explanation: str = Field(min_length=1, max_length=5000)


def _serialize_transition(row: ComplianceTransitionModel) -> dict:
    return {
        "id": row.id,
        "entity_id": row.entity_id,
        "previous_stage": row.previous_stage,
        "new_stage": row.new_stage,
        "rationale": row.rationale,
        "evidence_ids": row.evidence_ids or [],
        "corroboration_reference": row.corroboration_reference,
        "str_reference": row.str_reference,
        "case_id": row.case_id,
        "legal_or_policy_basis": row.legal_or_policy_basis,
        "actor": row.actor,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def _serialize_screening(row: ScreeningHitModel) -> dict:
    return {
        "id": row.id,
        "entity_id": row.entity_id,
        "category": row.category,
        "source": row.source,
        "match_name": row.match_name,
        "status": row.status,
        "cleared_by": row.cleared_by,
        "cleared_at": row.cleared_at.isoformat() if row.cleared_at else None,
        "clearance_rationale": row.clearance_rationale,
        "supporting_evidence_ids": row.supporting_evidence_ids or [],
        "metadata": row.metadata_json or {},
        "received_at": row.received_at.isoformat() if row.received_at else None,
    }


@router.post("/{entity_id}/compliance-transitions")
def create_compliance_transition(
    entity_id: str,
    body: ComplianceTransitionCreate,
    request_org: str | None = Header(default=None, alias="X-Org-Id"),
    idempotency_key: str | None = Header(default=None, alias="X-Idempotency-Key"),
    user: dict = Depends(require_role("compliance_officer", "admin")),
):
    org_id = tenant_scope() if not request_org else request_org
    previous_stage = "MONITORING"
    adverse_stage = body.new_stage.strip().upper() in {"EDD_REQUIRED", "RESTRICTED", "BLOCKED", "CLOSED"}

    with session_scope() as s:
        known = s.get(CompanyModel, entity_id)
        if not known:
            known = s.scalars(select(RiskAssessmentModel).where(RiskAssessmentModel.entity_id == entity_id).limit(1)).first()
        if not known:
            raise HTTPException(status_code=404, detail="entity not found")

        if idempotency_key:
            existing = s.scalars(
                select(ComplianceTransitionModel).where(
                    ComplianceTransitionModel.org_id == org_id,
                    ComplianceTransitionModel.entity_id == entity_id,
                    ComplianceTransitionModel.idempotency_key == idempotency_key,
                ).limit(1)
            ).first()
            if existing:
                return _serialize_transition(existing)

        if adverse_stage:
            open_screening = s.scalars(
                select(ScreeningHitModel).where(
                    ScreeningHitModel.org_id == org_id,
                    ScreeningHitModel.entity_id == entity_id,
                    ScreeningHitModel.status == "OPEN",
                )
            ).first()
            if open_screening:
                raise HTTPException(status_code=409, detail="uncleared screening hit prevents adverse transition")
            if not body.str_reference and not body.case_id:
                raise HTTPException(status_code=409, detail="STR or case reference required for adverse transition")

        evidence_ids = sorted(set(body.evidence_ids))
        if evidence_ids:
            evidence = s.scalars(
                select(CaseEvidenceItemModel).where(CaseEvidenceItemModel.id.in_(evidence_ids))
            ).all()
            found = {row.id for row in evidence}
            missing = sorted(set(evidence_ids) - found)
            if missing:
                raise HTTPException(status_code=404, detail=f"evidence not found: {missing}")
            if body.case_id:
                wrong_case = [row.id for row in evidence if row.case_id != body.case_id]
                if wrong_case:
                    raise HTTPException(status_code=400, detail="evidence must belong to the referenced case")

        if body.case_id:
            case = s.get(InvestigationCaseModel, body.case_id)
            if not case or case.entity_id != entity_id:
                raise HTTPException(status_code=404, detail="case not found for entity")

        latest = s.scalars(
            select(ComplianceTransitionModel)
            .where(ComplianceTransitionModel.org_id == org_id, ComplianceTransitionModel.entity_id == entity_id)
            .order_by(ComplianceTransitionModel.id.desc())
            .limit(1)
        ).first()
        if latest:
            previous_stage = latest.new_stage

        row = ComplianceTransitionModel(
            org_id=org_id,
            entity_id=entity_id,
            previous_stage=previous_stage,
            new_stage=body.new_stage.strip().upper(),
            rationale=body.rationale.strip(),
            evidence_ids=evidence_ids,
            corroboration_reference=body.corroboration_reference,
            str_reference=body.str_reference,
            case_id=body.case_id,
            legal_or_policy_basis=body.legal_or_policy_basis,
            actor=user["sub"],
            idempotency_key=idempotency_key,
        )
        s.add(row)
        s.flush()
        s.add(AuditLogModel(
            case_id=body.case_id,
            actor=user["sub"],
            action="COMPLIANCE_STAGE_TRANSITION",
            detail={"entity_id": entity_id, "previous_stage": previous_stage, "new_stage": row.new_stage,
                    "evidence_ids": evidence_ids, "transition_id": row.id},
        ))
        s.flush()
        return _serialize_transition(row)


@router.get("/{entity_id}/compliance-transitions")
def list_compliance_transitions(
    entity_id: str,
    cursor: int | None = Query(default=None, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    request_org: str | None = Header(default=None, alias="X-Org-Id"),
    user: dict = Depends(require_user),
):
    org_id = tenant_scope() if not request_org else request_org
    with session_scope() as s:
        stmt = select(ComplianceTransitionModel).where(
            ComplianceTransitionModel.org_id == org_id,
            ComplianceTransitionModel.entity_id == entity_id,
        )
        if cursor:
            stmt = stmt.where(ComplianceTransitionModel.id < cursor)
        stmt = stmt.order_by(ComplianceTransitionModel.id.desc()).limit(limit)
        rows = s.scalars(stmt).all()
        total = len(s.scalars(select(ComplianceTransitionModel).where(
            ComplianceTransitionModel.org_id == org_id,
            ComplianceTransitionModel.entity_id == entity_id,
        ).limit(10000)).all())
        return {"items": [_serialize_transition(r) for r in rows], "total": total}


@router.get("/{entity_id}/device-linkages")
def list_device_linkages(
    entity_id: str,
    cursor: int | None = Query(default=None, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    request_org: str | None = Header(default=None, alias="X-Org-Id"),
    user: dict = Depends(require_user),
):
    org_id = tenant_scope() if not request_org else request_org
    with session_scope() as s:
        stmt = select(DeviceLinkageModel).where(
            DeviceLinkageModel.org_id == org_id,
            DeviceLinkageModel.entity_id == entity_id,
        )
        if cursor:
            stmt = stmt.where(DeviceLinkageModel.id < cursor)
        rows = s.scalars(stmt.order_by(DeviceLinkageModel.id.desc()).limit(limit)).all()
        total = len(s.scalars(select(DeviceLinkageModel).where(
            DeviceLinkageModel.org_id == org_id,
            DeviceLinkageModel.entity_id == entity_id,
        ).limit(10000)).all())
        return {
            "items": [{
                "id": r.id,
                "entity_id": r.entity_id,
                "device_fingerprint": r.device_fingerprint,
                "link_type": r.link_type,
                "confidence": r.confidence,
                "evidence_ids": r.evidence_ids or [],
                "observed_at": r.observed_at.isoformat() if r.observed_at else None,
            } for r in rows],
            "total": total,
        }


@router.get("/{entity_id}/screening")
def screening_results(
    entity_id: str,
    request_org: str | None = Header(default=None, alias="X-Org-Id"),
    user: dict = Depends(require_role("admin", "compliance_officer", "analyst")),
):
    org_id = tenant_scope() if not request_org else request_org
    with session_scope() as s:
        rows = s.scalars(select(ScreeningHitModel).where(
            ScreeningHitModel.org_id == org_id,
            ScreeningHitModel.entity_id == entity_id,
        ).order_by(ScreeningHitModel.received_at.desc())).all()
        result = {
            "sanctions": [],
            "pep": [],
            "litigation": [],
            "bankruptcy": [],
            "adverse_media": [],
            "hits": [_serialize_screening(r) for r in rows],
        }
        for row in rows:
            key = (row.category or "").lower()
            if key in {"sanctions", "pep", "litigation", "bankruptcy", "adverse_media"}:
                result[key].append(_serialize_screening(row))
        return result


@router.post("/{entity_id}/screening/{hit_id}/clear")
def clear_screening_hit(
    entity_id: str,
    hit_id: int,
    body: ScreeningClearCreate,
    request_org: str | None = Header(default=None, alias="X-Org-Id"),
    user: dict = Depends(require_role("admin", "compliance_officer")),
):
    org_id = tenant_scope() if not request_org else request_org
    evidence_ids = sorted(set(body.supporting_evidence_ids))
    with session_scope() as s:
        row = s.get(ScreeningHitModel, hit_id)
        if not row or row.org_id != org_id or row.entity_id != entity_id:
            raise HTTPException(status_code=404, detail="screening hit not found")
        if evidence_ids:
            evidence = s.scalars(select(CaseEvidenceItemModel).where(CaseEvidenceItemModel.id.in_(evidence_ids))).all()
            if {r.id for r in evidence} != set(evidence_ids):
                raise HTTPException(status_code=404, detail="supporting evidence not found")
        row.status = "CLEARED"
        row.cleared_by = user["sub"]
        row.cleared_at = datetime.now(timezone.utc)
        row.clearance_rationale = body.rationale.strip()
        row.supporting_evidence_ids = evidence_ids
        s.add(row)
        s.flush()
        s.add(AuditLogModel(actor=user["sub"], action="SCREENING_HIT_CLEARED",
                            detail={"entity_id": entity_id, "hit_id": hit_id,
                                    "evidence_ids": evidence_ids, "rationale": body.rationale.strip()[:500]}))
        s.flush()
        return _serialize_screening(row)


@router.get("/{entity_id}/source-of-funds")
def get_source_of_funds(
    entity_id: str,
    request_org: str | None = Header(default=None, alias="X-Org-Id"),
    user: dict = Depends(require_user),
):
    org_id = tenant_scope() if not request_org else request_org
    with session_scope() as s:
        row = s.scalars(select(SourceOfFundsModel).where(
            SourceOfFundsModel.org_id == org_id,
            SourceOfFundsModel.entity_id == entity_id,
        ).limit(1)).first()
        if not row:
            return {
                "entity_id": entity_id,
                "verification_status": "UNVERIFIED",
                "explanation": "",
                "evidence_ids": [],
                "verified_by": None,
                "verified_at": None,
            }
        return {
            "entity_id": row.entity_id,
            "verification_status": row.verification_status,
            "explanation": row.explanation,
            "evidence_ids": row.evidence_ids or [],
            "verified_by": row.verified_by,
            "verified_at": row.verified_at.isoformat() if row.verified_at else None,
        }


@router.post("/{entity_id}/source-of-funds/verify")
def verify_source_of_funds(
    entity_id: str,
    body: SourceOfFundsVerifyCreate,
    request_org: str | None = Header(default=None, alias="X-Org-Id"),
    user: dict = Depends(require_role("admin", "compliance_officer")),
):
    status_name = body.verification_status.strip().upper()
    if status_name not in {"UNVERIFIED", "PENDING", "VERIFIED", "REJECTED"}:
        raise HTTPException(status_code=400, detail="invalid verification_status")
    evidence_ids = sorted(set(body.evidence_ids))
    org_id = tenant_scope() if not request_org else request_org
    with session_scope() as s:
        if evidence_ids:
            evidence = s.scalars(select(CaseEvidenceItemModel).where(CaseEvidenceItemModel.id.in_(evidence_ids))).all()
            if {r.id for r in evidence} != set(evidence_ids):
                raise HTTPException(status_code=404, detail="evidence not found")
        row = s.scalars(select(SourceOfFundsModel).where(
            SourceOfFundsModel.org_id == org_id,
            SourceOfFundsModel.entity_id == entity_id,
        ).limit(1)).first()
        if not row:
            row = SourceOfFundsModel(org_id=org_id, entity_id=entity_id)
            s.add(row)
        row.verification_status = status_name
        row.explanation = body.explanation.strip()
        row.evidence_ids = evidence_ids
        row.verified_by = user["sub"]
        row.verified_at = datetime.now(timezone.utc)
        s.flush()
        s.add(AuditLogModel(actor=user["sub"], action="SOURCE_OF_FUNDS_VERIFIED",
                            detail={"entity_id": entity_id, "status": status_name,
                                    "evidence_ids": evidence_ids}))
        s.flush()
        return {
            "entity_id": row.entity_id,
            "verification_status": row.verification_status,
            "explanation": row.explanation,
            "evidence_ids": row.evidence_ids or [],
            "verified_by": row.verified_by,
            "verified_at": row.verified_at.isoformat() if row.verified_at else None,
        }


@router.get("/{entity_id}/risk-assessment")
def get_risk_assessment(
    entity_id: str,
    user: dict = Depends(require_user),
):
    with session_scope() as s:
        rows = s.scalars(
            select(RiskAssessmentModel)
            .where(RiskAssessmentModel.entity_id == entity_id)
            .order_by(RiskAssessmentModel.id.desc())
            .limit(1)
        ).all()
        if not rows:
            raise HTTPException(status_code=404, detail="risk assessment not found")
        row = rows[0]
        explanation = row.explanation or {}
        contributions = explanation.get("rule_contributions")
        if not isinstance(contributions, list):
            contributions = [
                {
                    "rule_id": key,
                    "contribution": value,
                    "legal_basis": "VERIFY LEGAL AUTHORITY",
                }
                for key, value in (explanation.items() if isinstance(explanation, dict) else [])
                if key not in {"score", "classification"}
            ]
        return {
            "entity_id": row.entity_id,
            "score": float(row.score),
            "classification": row.classification,
            "rule_contributions": contributions,
            "legal_basis": explanation.get("legal_basis", "VERIFY LEGAL AUTHORITY"),
            "computed_at": row.created_at.isoformat() if row.created_at else None,
            "disclaimer": "Monitoring indicator only; requires documented analyst and compliance review.",
        }
