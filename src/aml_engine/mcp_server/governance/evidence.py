from __future__ import annotations

from sqlalchemy import select

from aml_engine.database.models_advanced import EvidenceLineageModel


class EvidenceLineageService:
    def __init__(self, session) -> None:
        self.session = session

    def record(
        self,
        *,
        org_id: str,
        result_type: str,
        result_id: str,
        source_type: str,
        source_id: str,
        transformation: str = "direct",
        policy_version: str = "v1",
        model_version: str | None = None,
        decision_id: int | None = None,
        source_timestamp=None,
    ) -> dict:
        row = EvidenceLineageModel(
            org_id=org_id,
            decision_id=decision_id,
            result_type=result_type,
            result_id=result_id,
            source_type=source_type,
            source_id=source_id,
            source_timestamp=source_timestamp,
            transformation=transformation,
            policy_version=policy_version,
            model_version=model_version,
        )
        self.session.add(row)
        self.session.flush()
        return self.serialize(row)

    def list_for_result(self, *, org_id: str, result_type: str, result_id: str) -> list[dict]:
        rows = self.session.scalars(
            select(EvidenceLineageModel)
            .where(
                EvidenceLineageModel.org_id == org_id,
                EvidenceLineageModel.result_type == result_type,
                EvidenceLineageModel.result_id == result_id,
            )
            .order_by(EvidenceLineageModel.created_at.desc())
        ).all()
        return [self.serialize(row) for row in rows]

    @staticmethod
    def serialize(row: EvidenceLineageModel) -> dict:
        return {
            "id": row.id,
            "decision_id": row.decision_id,
            "result_type": row.result_type,
            "result_id": row.result_id,
            "source_type": row.source_type,
            "source_id": row.source_id,
            "source_timestamp": row.source_timestamp.isoformat() if row.source_timestamp else None,
            "transformation": row.transformation,
            "policy_version": row.policy_version,
            "model_version": row.model_version,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
