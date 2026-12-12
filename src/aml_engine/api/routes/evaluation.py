from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from aml_engine.evaluation.runner import EvaluationRunner
from aml_engine.security.auth import require_role

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


@router.get("/datasets")
def list_datasets(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    root = Path("evaluation/datasets")
    files = []
    if root.exists():
        for p in sorted(root.glob("*.json")):
            files.append({"name": p.name, "path": str(p).replace("\\", "/")})
    return {"datasets": files}


@router.post("/run/{dataset_name}")
def run_dataset(dataset_name: str, save: bool = True, user: dict = Depends(require_role("admin", "compliance_officer"))):
    p = Path("evaluation/datasets") / dataset_name
    if not p.exists():
        raise HTTPException(status_code=404, detail="dataset not found")
    runner = EvaluationRunner()
    report = runner.run_file(p)
    payload = report.to_dict()
    if save:
        payload["saved_report"] = runner.save_report(report, dataset_name=dataset_name)
    return payload


@router.get("/metrics/{dataset_name}")
def latest_metrics(dataset_name: str, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    p = Path("evaluation/reports") / f"{Path(dataset_name).stem}.metrics.json"
    if not p.exists():
        raise HTTPException(status_code=404, detail="metrics not found; run evaluation first")
    import json
    return json.loads(p.read_text(encoding="utf-8"))
