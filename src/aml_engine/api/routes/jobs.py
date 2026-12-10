from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from aml_engine.security.auth import require_role

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/run-pipeline")
def run_pipeline_job(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    try:
        from aml_engine.workers.tasks import run_pipeline_task
        task = run_pipeline_task.delay()
        return {"status": "queued", "job": "run_pipeline", "task_id": task.id}
    except Exception:
        # fallback: run synchronously (dev/no broker)
        from scripts.run_pipeline import main
        main(seed_if_empty=False)
        return {"status": "completed", "job": "run_pipeline", "mode": "sync"}


@router.post("/generate-str")
def generate_str_job(case_id: str, entity_id: str, user: dict = Depends(require_role("admin", "compliance_officer"))):
    try:
        from aml_engine.workers.tasks import generate_str_task
        task = generate_str_task.delay(case_id=case_id, entity_id=entity_id)
        return {"status": "queued", "job": "generate_str", "task_id": task.id, "case_id": case_id}
    except Exception:
        from aml_engine.workers.tasks import generate_str_task
        # direct call fallback
        res = generate_str_task.run(case_id=case_id, entity_id=entity_id)  # type: ignore
        return {"status": "completed", "job": "generate_str", "result": res}
