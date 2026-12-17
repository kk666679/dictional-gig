from __future__ import annotations

from pathlib import Path

import yaml
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from aml_engine.core.config import get_config
from aml_engine.security.auth import require_role, require_user

router = APIRouter(prefix="/rules", tags=["rules"])


def _path() -> Path:
    cfg = get_config()
    return cfg.base_dir / "configs" / "detection_rules.yaml"


@router.get("")
def list_rules(user: dict = Depends(require_user)):
    p = _path()
    data = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {"rules": {}}
    return data


class RulePatch(BaseModel):
    enabled: bool | None = None
    description: str | None = None


@router.patch("/{rule_id}")
def update_rule(rule_id: str, body: RulePatch, user: dict = Depends(require_role("admin", "compliance_officer"))):
    p = _path()
    data = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {"rules": {}}
    rules = data.setdefault("rules", {})
    if rule_id not in rules:
        raise HTTPException(status_code=404, detail="rule not found")
    if body.enabled is not None:
        rules[rule_id]["enabled"] = bool(body.enabled)
    if body.description is not None:
        rules[rule_id]["description"] = body.description
    p.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return {"rule_id": rule_id, "rule": rules[rule_id], "note": "Detection engine reads config on each evaluation; restart workers for long-lived processes if needed."}
