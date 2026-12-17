from __future__ import annotations

from typing import Any, Iterable

from sqlalchemy import select

from aml_engine.database.connection import session_scope
from aml_engine.database.models import (
    AuditLogModel,
    CompanyModel,
    DetectionFindingModel,
    InvestigationCaseModel,
    RiskAssessmentModel,
    TransactionModel,
)


class TransactionRepository:
    def list(self, limit: int = 500) -> list[TransactionModel]:
        with session_scope() as s:
            return list(s.scalars(select(TransactionModel).order_by(TransactionModel.transaction_time.desc()).limit(limit)).all())

    def add_many(self, rows: Iterable[dict[str, Any]]) -> int:
        n = 0
        with session_scope() as s:
            for row in rows:
                s.add(TransactionModel(**row))
                n += 1
        return n


class FindingRepository:
    def list_review_required(self) -> list[DetectionFindingModel]:
        with session_scope() as s:
            return list(s.scalars(select(DetectionFindingModel).where(DetectionFindingModel.status == 'REVIEW_REQUIRED')).all())


class CaseRepository:
    def get(self, case_id: str) -> InvestigationCaseModel | None:
        with session_scope() as s:
            return s.get(InvestigationCaseModel, case_id)

    def list(self) -> list[InvestigationCaseModel]:
        with session_scope() as s:
            return list(s.scalars(select(InvestigationCaseModel).order_by(InvestigationCaseModel.created_at.desc())).all())


class AuditRepository:
    def log(self, *, action: str, actor: str = 'system', case_id: str | None = None, detail: dict | None = None) -> None:
        with session_scope() as s:
            s.add(AuditLogModel(action=action, actor=actor, case_id=case_id, detail=detail or {}))
