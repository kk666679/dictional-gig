from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select

from aml_engine.database.models import AuditLogModel
from aml_engine.database.models_advanced import GovernanceDecisionModel


class ApprovalService:
    def __init__(self, session) -> None:
        self.session = session

    def request(
        self,
        *,
        org_id: str,
        subject_type: str,
        subject_id: str,
        proposed_action: str,
        rationale: str,
        evidence_ids: list[int],
        requested_by: str,
        policy_version: str = "v1",
        model_version: str | None = None,
    ) -> dict:
        if not rationale.strip():
            raise ValueError("rationale is required")
        row = GovernanceDecisionModel(
            org_id=org_id,
            subject_type=subject_type.strip().upper(),
            subject_id=subject_id,
            proposed_action=proposed_action.strip(),
            rationale=rationale.strip(),
            evidence_ids=sorted(set(evidence_ids)),
            policy_version=policy_version,
            model_version=model_version,
            status="PENDING",
            requested_by=requested_by,
        )
        self.session.add(row)
        self.session.flush()
        self.session.add(AuditLogModel(
            actor=requested_by,
            action="GOVERNANCE_APPROVAL_REQUESTED",
            detail={"decision_id": row.id, "subject_type": row.subject_type, "subject_id": row.subject_id,
                    "proposed_action": row.proposed_action, "policy_version": policy_version},
        ))
        self.session.flush()
        return self.serialize(row)

    def decide(
        self,
        *,
        org_id: str,
        decision_id: int,
        approved: bool,
        reviewed_by: str,
        review_rationale: str,
    ) -> dict:
        row = self.session.get(GovernanceDecisionModel, decision_id)
        if not row or row.org_id != org_id:
            raise LookupError("approval request not found")
        if row.status != "PENDING":
            raise ValueError("approval request already decided")
        if not review_rationale.strip():
            raise ValueError("review rationale is required")
        row.status = "APPROVED" if approved else "REJECTED"
        row.reviewed_by = reviewed_by
        row.review_rationale = review_rationale.strip()
        row.reviewed_at = datetime.now(timezone.utc)
        self.session.add(row)
        self.session.flush()
        self.session.add(AuditLogModel(
            actor=reviewed_by,
            action="GOVERNANCE_APPROVAL_DECIDED",
            detail={"decision_id": row.id, "status": row.status, "rationale": row.review_rationale},
        ))
        self.session.flush()
        return self.serialize(row)

    def list(self, *, org_id: str, status: str | None = None, limit: int = 50) -> list[dict]:
        stmt = select(GovernanceDecisionModel).where(GovernanceDecisionModel.org_id == org_id)
        if status:
            stmt = stmt.where(GovernanceDecisionModel.status == status.strip().upper())
        stmt = stmt.order_by(GovernanceDecisionModel.requested_at.desc()).limit(max(1, min(limit, 200)))
        return [self.serialize(row) for row in self.session.scalars(stmt).all()]

    @staticmethod
    def serialize(row: GovernanceDecisionModel) -> dict:
        return {
            "id": row.id,
            "org_id": row.org_id,
            "subject_type": row.subject_type,
            "subject_id": row.subject_id,
            "proposed_action": row.proposed_action,
            "rationale": row.rationale,
            "evidence_ids": row.evidence_ids or [],
            "policy_version": row.policy_version,
            "model_version": row.model_version,
            "status": row.status,
            "requested_by": row.requested_by,
            "reviewed_by": row.reviewed_by,
            "review_rationale": row.review_rationale,
            "requested_at": row.requested_at.isoformat() if row.requested_at else None,
            "reviewed_at": row.reviewed_at.isoformat() if row.reviewed_at else None,
        }
