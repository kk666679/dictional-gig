from __future__ import annotations

from aml_engine.core.config import get_config
from aml_engine.workers.celery_app import celery_app


def _run_pipeline():
    from scripts.run_pipeline import main
    main(seed_if_empty=False)
    return {"status": "ok"}


def _generate_str(case_id: str, entity_id: str):
    from sqlalchemy import select
    from aml_engine.database.connection import session_scope
    from aml_engine.database.models import DetectionFindingModel, RiskAssessmentModel, TransactionModel
    from aml_engine.reporting.str_generator import STRGenerator

    cfg = get_config()
    with session_scope() as s:
        risk = s.scalars(select(RiskAssessmentModel).where(RiskAssessmentModel.entity_id == entity_id).order_by(RiskAssessmentModel.id.desc())).first()
        risk_payload = None
        if risk:
            risk_payload = {
                "score": float(risk.score),
                "classification": risk.classification,
                "explanation": risk.explanation or {"rule_hits": [], "summary": "No explanation available.", "disclaimer": "Review priority only; not a legal determination."},
            }
        findings = [{
            "rule_id": f.rule_id, "status": f.status, "evidence": f.evidence, "transaction_id": f.transaction_id
        } for f in s.scalars(select(DetectionFindingModel).where(DetectionFindingModel.entity_id == entity_id)).all()]
        txns = [{
            "transaction_id": t.transaction_id, "amount": float(t.amount),
            "source_account": t.source_account, "destination_account": t.destination_account
        } for t in s.scalars(select(TransactionModel)).all() if entity_id in (t.source_account, t.destination_account)]
    gen = STRGenerator(cfg.reporting.output_dir)
    draft = gen.generate(
        case_id=case_id,
        entity_id=entity_id,
        score=float(risk_payload["score"]) if risk_payload else 0.0,
        classification=risk_payload["classification"] if risk_payload else "MINIMAL",
        explanation=risk_payload["explanation"] if risk_payload else {"rule_hits": [], "summary": "No risk assessment found.", "disclaimer": "Review priority only; not a legal determination."},
        transactions=txns,
        findings=findings,
    )
    return {"status": "ok", "path": str(draft.path)}


class _SyncTask:
    def __init__(self, fn):
        self._fn = fn
        self.name = getattr(fn, "__name__", "sync_task")

    def delay(self, *args, **kwargs):
        result = self.run(*args, **kwargs)
        return type("SyncResult", (), {"id": "sync", "result": result, "status": "SUCCESS"})()

    def run(self, *args, **kwargs):
        return self._fn(*args, **kwargs)

    def apply_async(self, args=None, kwargs=None, **_options):
        return self.delay(*(args or ()), **(kwargs or {}))


if celery_app is not None:
    @celery_app.task(name="aml.run_pipeline", bind=True, max_retries=3)
    def run_pipeline_task(self):
        try:
            return _run_pipeline()
        except Exception as exc:
            raise self.retry(exc=exc, countdown=10)

    @celery_app.task(name="aml.generate_str", bind=True, max_retries=3)
    def generate_str_task(self, case_id: str, entity_id: str):
        try:
            return _generate_str(case_id, entity_id)
        except Exception as exc:
            raise self.retry(exc=exc, countdown=10)
else:
    run_pipeline_task = _SyncTask(_run_pipeline)
    generate_str_task = _SyncTask(_generate_str)
