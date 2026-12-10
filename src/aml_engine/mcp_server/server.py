from __future__ import annotations

from sqlalchemy import select

from aml_engine.database.connection import session_scope
from aml_engine.database.models import (
    DetectionFindingModel,
    InvestigationCaseModel,
    RiskAssessmentModel,
    TransactionModel,
)
from aml_engine.retrieval.service import search_evidence as _search_evidence

try:
    from fastmcp import FastMCP  # type: ignore
except Exception:  # pragma: no cover
    FastMCP = None


mcp = FastMCP('aml-transaction-intelligence') if FastMCP else None


def _list_alerts() -> list[dict]:
    with session_scope() as s:
        rows = s.scalars(select(DetectionFindingModel).where(DetectionFindingModel.status == 'REVIEW_REQUIRED')).all()
        return [{'id': r.id, 'rule_id': r.rule_id, 'transaction_id': r.transaction_id, 'entity_id': r.entity_id, 'evidence': r.evidence, 'triage_status': getattr(r, 'triage_status', 'NEW')} for r in rows]


def _entity_risk(entity_id: str) -> dict | None:
    with session_scope() as s:
        row = s.scalars(select(RiskAssessmentModel).where(RiskAssessmentModel.entity_id == entity_id).order_by(RiskAssessmentModel.id.desc())).first()
        if not row:
            return None
        return {'entity_id': row.entity_id, 'score': float(row.score), 'classification': row.classification, 'explanation': row.explanation}


def _list_cases() -> list[dict]:
    with session_scope() as s:
        rows = s.scalars(select(InvestigationCaseModel).order_by(InvestigationCaseModel.created_at.desc())).all()
        return [{'case_id': r.case_id, 'entity_id': r.entity_id, 'status': r.status, 'notes': r.notes} for r in rows]


def _transaction_for_account(account: str, limit: int = 50) -> list[dict]:
    with session_scope() as s:
        rows = s.scalars(select(TransactionModel).order_by(TransactionModel.transaction_time.desc())).all()
        out = []
        for t in rows:
            if account in (t.source_account, t.destination_account):
                out.append({'transaction_id': t.transaction_id, 'source_account': t.source_account, 'destination_account': t.destination_account, 'amount': float(t.amount), 'currency': t.currency, 'transaction_time': t.transaction_time.isoformat(), 'transaction_purpose': t.transaction_purpose})
            if len(out) >= limit:
                break
        return out


if mcp:
    @mcp.tool()
    def list_alerts() -> list[dict]:
        """List all REVIEW_REQUIRED findings."""
        return _list_alerts()

    @mcp.tool()
    def entity_risk(entity_id: str) -> dict | None:
        """Get latest risk assessment for an entity."""
        return _entity_risk(entity_id)

    @mcp.tool()
    def search_evidence(case_id: str, query: str, top_k: int = 5) -> list[dict]:
        """Semantic search over case evidence (read-only)."""
        return _search_evidence(case_id, query, k=top_k)

    @mcp.tool()
    def list_cases() -> list[dict]:
        """List investigation cases."""
        return _list_cases()

    @mcp.tool()
    def transaction_for_account(account: str, limit: int = 50) -> list[dict]:
        """List recent transactions for an account."""
        return _transaction_for_account(account, limit=limit)


if __name__ == '__main__':
    if mcp is None:
        raise SystemExit('fastmcp is not installed')
    mcp.run()
