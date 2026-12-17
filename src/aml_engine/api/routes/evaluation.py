from __future__ import annotations

from pathlib import Path, PureWindowsPath

from fastapi import APIRouter, Depends, HTTPException

from aml_engine.core.config import resolve_project_path

try:
    from aml_engine.evaluation.runner import EvaluationRunner
except ModuleNotFoundError:
    EvaluationRunner = None
from aml_engine.security.auth import require_role

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


def _runner() -> "EvaluationRunner":
    if EvaluationRunner is None:
        raise HTTPException(status_code=503, detail="evaluation module not installed")
    return EvaluationRunner()


@router.get("/datasets")
def list_datasets(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    root = resolve_project_path(Path("evaluation") / "datasets")
    files = []
    if root.exists():
        for p in sorted(root.glob("*.json")):
            files.append({"name": p.name, "path": str(p).replace("\\", "/")})
    return {"datasets": files}


@router.post("/run/{dataset_name}")
def run_dataset(dataset_name: str, save: bool = True, user: dict = Depends(require_role("admin", "compliance_officer"))):
    if (
        Path(dataset_name).name != dataset_name
        or PureWindowsPath(dataset_name).name != dataset_name
        or Path(dataset_name).suffix.lower() != ".json"
    ):
        raise HTTPException(status_code=400, detail="invalid dataset name")
    root = resolve_project_path(Path("evaluation") / "datasets")
    p = (root / dataset_name).resolve()
    if p.parent != root or not p.is_file():
        raise HTTPException(status_code=404, detail="dataset not found")
    runner = _runner()
    report = runner.run_file(p)
    payload = report.to_dict()
    if save:
        payload["saved_report"] = runner.save_report(report, dataset_name=dataset_name)
    return payload


@router.get("/metrics/{dataset_name}")
def latest_metrics(dataset_name: str, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    if Path(dataset_name).name != dataset_name or PureWindowsPath(dataset_name).name != dataset_name:
        raise HTTPException(status_code=400, detail="invalid dataset name")
    p = resolve_project_path(Path("evaluation") / "reports" / f"{Path(dataset_name).stem}.metrics.json")
    if not p.exists():
        raise HTTPException(status_code=404, detail="metrics not found; run evaluation first")
    import json
    return json.loads(p.read_text(encoding="utf-8"))
