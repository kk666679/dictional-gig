from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from aml_engine.core.config import get_config
from aml_engine.security.auth import require_role
from aml_engine.services.minimax_h3 import (
    build_fl2va_prompt,
    build_i2va_prompt,
    build_minimax_h3_request,
    build_t2va_prompt,
    inspect_runtime_contract,
    local_capabilities,
    prompt_guide,
)

router = APIRouter(prefix="/minimax-h3", tags=["minimax-h3"])


class PromptBuildIn(BaseModel):
    task: str = Field("t2va", pattern="^(t2va|i2va|fl2va)$")
    scene: str = Field(..., min_length=1, max_length=8000)
    duration_seconds: int = Field(10, ge=4, le=15)
    aspect: str = Field("16:9", max_length=32)
    language: str = Field("English", max_length=64)
    visual_notes: str = Field("", max_length=4000)
    audio_notes: str = Field("", max_length=4000)


class RequestBuildIn(BaseModel):
    task: str = Field(..., pattern="^(t2va|i2va|fl2va|ref2va)$")
    prompt: str = Field(..., min_length=1)
    conditions: list[dict[str, Any]] = Field(default_factory=list)
    short_edge: int | None = Field(default=None, ge=256, le=4096)
    aspect_ratio: str = Field("auto", max_length=32)
    duration_seconds: int = Field(10, ge=4, le=15)
    seed: int = 0


@router.get("/status")
def minimax_h3_status(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    cfg = get_config()
    caps = local_capabilities()
    caps["config"] = {
        "enabled": cfg.minimax_h3.enabled,
        "repo_path": cfg.minimax_h3.repo_path,
        "api_base_configured": bool(cfg.minimax_h3.api_base_url),
        "sglang_base_configured": bool(cfg.minimax_h3.sglang_base_url),
        "api_key_env": cfg.minimax_h3.api_key_env,
        "trust_remote_code": cfg.minimax_h3.trust_remote_code,
    }
    return caps


@router.get("/prompt-guides/{name}")
def minimax_h3_prompt_guide(name: str, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    try:
        return prompt_guide(name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="prompt guide not found")
    except ValueError:
        raise HTTPException(status_code=400, detail="invalid prompt guide path")


@router.post("/prompt/build")
def minimax_h3_build_prompt(body: PromptBuildIn, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    if body.task == "t2va":
        prompt = build_t2va_prompt(
            scene=body.scene,
            duration_seconds=body.duration_seconds,
            aspect=body.aspect,
            language=body.language,
            visual_notes=body.visual_notes,
            audio_notes=body.audio_notes,
        )
    elif body.task == "i2va":
        prompt = build_i2va_prompt(scene=body.scene, duration_seconds=body.duration_seconds, language=body.language)
    else:
        prompt = build_fl2va_prompt(scene=body.scene, duration_seconds=body.duration_seconds, language=body.language)
    return {"task": body.task, "prompt": prompt, "disclaimer": "Prompt template only; review before generation."}


@router.post("/request/build")
def minimax_h3_build_request(body: RequestBuildIn, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    req = build_minimax_h3_request(
        task=body.task,
        prompt=body.prompt,
        conditions=body.conditions,
        short_edge=body.short_edge,
        aspect_ratio=body.aspect_ratio,
        duration_seconds=body.duration_seconds,
        seed=body.seed,
    )
    return {"request": req, "disclaimer": "Request shape follows local script contracts; verify against runtime pipeline before execution."}


@router.post("/runtime/inspect")
def minimax_h3_runtime_inspect(
    repo_path: str | None = Query(default=None),
    out_path: str | None = Query(default=None),
    user: dict = Depends(require_role("admin")),
):
    try:
        return inspect_runtime_contract(repo_path=repo_path, out_path=out_path)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"inspection_failed:{type(e).__name__}")
