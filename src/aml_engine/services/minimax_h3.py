"""MiniMax-H3 local asset integration.

This module exposes repository-grounded capabilities from the local MiniMax-H3
model folder (configs/docs/scripts) without loading model weights. Runtime
pipeline orchestration is provided by Diffusers ModularPipeline remote code and
must be discovered via scripts/inspect_minimax_h3_runtime_contract.py.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aml_engine.core.config import get_config, resolve_project_path


@dataclass(frozen=True)
class MiniMaxH3Paths:
    root: Path

    @property
    def model_index(self) -> Path:
        return self.root / "model_index.json"

    @property
    def modular_model_index(self) -> Path:
        return self.root / "modular_model_index.json"

    @property
    def readme(self) -> Path:
        return self.root / "README.md"

    @property
    def scripts_readme(self) -> Path:
        return self.root / "scripts" / "readme"

    @property
    def docs(self) -> Path:
        return self.root / "docs"


def resolve_repo_path(repo_path: str | None = None) -> Path:
    cfg = get_config()
    raw = (repo_path or cfg.minimax_h3.repo_path or "MiniMax-H3").strip()
    return resolve_project_path(raw)


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _component_summary(model_index: dict[str, Any]) -> dict[str, str]:
    out: dict[str, str] = {}
    for key, value in model_index.items():
        if key.startswith("_") or not isinstance(value, list) or len(value) < 2:
            continue
        out[key] = f"{value[0]}.{value[1]}"
    return out


def _load_scheduler_shift(path: Path) -> float | int | None:
    data = _read_json(path)
    if not data:
        return None
    return data.get("shift")


def local_capabilities(repo_path: str | None = None) -> dict[str, Any]:
    cfg = get_config().minimax_h3
    root = resolve_repo_path(repo_path)
    if not root.exists():
        bundled = Path(__file__).resolve().parents[1] / "data" / "minimax_h3"
        if bundled.exists():
            root = bundled
    paths = MiniMaxH3Paths(root)
    model_index = _read_json(paths.model_index) or {}
    modular_index = _read_json(paths.modular_model_index) or {}

    transformer = _read_json(root / "transformer" / "config.json") or {}
    transformer_ref = _read_json(root / "transformer_ref" / "config.json") or {}
    vae = _read_json(root / "vae" / "config.json") or {}
    audio_vae = _read_json(root / "audio_vae" / "config.json") or {}
    processor = _read_json(root / "processor" / "preprocessor_config.json") or {}
    text_encoder = _read_json(root / "text_encoder" / "config.json") or {}

    scripts = []
    if paths.scripts_readme.exists():
        scripts = sorted(p.name for p in paths.scripts_readme.glob("*.sh"))

    docs = []
    if paths.docs.exists():
        docs = sorted(p.name for p in paths.docs.glob("*.md"))

    return {
        "enabled": cfg.enabled,
        "repo_path": str(root),
        "exists": root.exists(),
        "has_model_index": paths.model_index.exists(),
        "has_modular_model_index": paths.modular_model_index.exists(),
        "model_index": {
            "_class_name": model_index.get("_class_name"),
            "_diffusers_version": model_index.get("_diffusers_version"),
            "_blocks_class_name": model_index.get("_blocks_class_name"),
            "components": _component_summary(model_index),
        },
        "modular_model_index": {
            "_class_name": modular_index.get("_class_name"),
            "_diffusers_version": modular_index.get("_diffusers_version"),
            "_blocks_class_name": modular_index.get("_blocks_class_name"),
        },
        "contracts": {
            "text_embedding_dim": (text_encoder.get("text_config") or {}).get("hidden_size"),
            "video_latent_channels": vae.get("latent_channels"),
            "audio_latent_channels": audio_vae.get("latent_channels"),
            "video_spatial_downsample_factors": vae.get("spatial_downsample_factors"),
            "video_temporal_downsample_factors": vae.get("temporal_downsample_factors"),
            "audio_encoder_rates": audio_vae.get("encoder_rates"),
            "audio_sample_rate": audio_vae.get("sampling_rate"),
            "video_scheduler_shift": _load_scheduler_shift(root / "scheduler" / "scheduler_config.json"),
            "audio_scheduler_shift": _load_scheduler_shift(root / "audio_scheduler" / "scheduler_config.json"),
            "transformer": {
                "num_layers": transformer.get("num_layers"),
                "num_attention_heads": transformer.get("num_attention_heads"),
                "attention_head_dim": transformer.get("attention_head_dim"),
                "hidden_size": transformer.get("hidden_size"),
                "text_dim": transformer.get("text_dim"),
                "in_channels": transformer.get("in_channels"),
                "audio_in_channels": transformer.get("audio_in_channels"),
                "patch_size": transformer.get("patch_size"),
            },
            "transformer_ref_matches_transformer": transformer == transformer_ref and bool(transformer),
            "processor": {
                "class": processor.get("processor_class"),
                "patch_size": processor.get("patch_size"),
                "temporal_patch_size": processor.get("temporal_patch_size"),
                "merge_size": processor.get("merge_size"),
            },
        },
        "workflow_scripts": scripts,
        "docs": docs,
        "prompt_guides": [d for d in docs if d.startswith("VIDEO_PROMPT_WRITING_GUIDE")],
        "api": {
            "base_url_configured": bool(cfg.api_base_url),
            "sglang_base_url_configured": bool(cfg.sglang_base_url),
            "api_key_env": cfg.api_key_env,
        },
        "runtime_discovery": {
            "required": True,
            "reason": "Modular pipeline/block signatures are provided by Diffusers remote code, not vendored locally.",
            "inspection_script": "scripts/inspect_minimax_h3_runtime_contract.py",
            "command": "python scripts/inspect_minimax_h3_runtime_contract.py --repo ./MiniMax-H3 --out minimax_h3_runtime_contract.json",
        },
        "disclaimer": "Local repo inspection only; no model weights loaded and no generation executed.",
    }


def prompt_guide(path_name: str, *, repo_path: str | None = None, max_chars: int = 12000) -> dict[str, Any]:
    root = resolve_repo_path(repo_path)
    docs = (root / "docs").resolve()
    target = (docs / path_name).resolve()
    if docs not in target.parents and target != docs:
        raise ValueError("invalid prompt guide path")
    if not target.exists() or target.suffix.lower() != ".md":
        raise FileNotFoundError(path_name)
    text = target.read_text(encoding="utf-8", errors="replace")
    return {
        "path": str(target),
        "name": target.name,
        "content": text[:max_chars],
        "truncated": len(text) > max_chars,
    }


def build_t2va_prompt(
    *,
    scene: str,
    duration_seconds: int = 10,
    aspect: str = "16:9",
    language: str = "English",
    visual_notes: str = "",
    audio_notes: str = "",
) -> str:
    duration_seconds = max(4, min(15, int(duration_seconds)))
    return (
        "integrated_multimodal_description: "
        f"[Shot 1] Live-action, cinematic, {scene.strip()} "
        f"Aspect ratio {aspect}. Duration {duration_seconds} seconds. "
        f"Language context: {language}. "
        f"{visual_notes.strip()} ".strip()
        + "\n\n"
        + "overall_soundscape: "
        + (audio_notes.strip() or "Natural ambient sound aligned to visible actions and environment.")
        + "\n\n"
        + "non_diegetic_music: N/A"
    )


def build_i2va_prompt(*, scene: str, duration_seconds: int = 8, language: str = "English") -> str:
    duration_seconds = max(4, min(15, int(duration_seconds)))
    return (
        "For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.\n\n"
        "integrated_multimodal_description: "
        f"[Shot 1] Live-action, cinematic, {scene.strip()} "
        f"Maintain first-frame identity and continuity. Duration {duration_seconds} seconds. Language context: {language}.\n\n"
        "overall_soundscape: Natural ambient sound aligned to visible actions and environment.\n\n"
        "non_diegetic_music: N/A"
    )


def build_fl2va_prompt(*, scene: str, duration_seconds: int = 8, language: str = "English") -> str:
    duration_seconds = max(4, min(15, int(duration_seconds)))
    end = f"{duration_seconds:.2f}"
    return (
        "How the reference pictures align with the target video — "
        f"Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; "
        f"Picture 2 (from Shot 1) aligns with the {end}-second mark of the target video.\n\n"
        "integrated_multimodal_description: "
        f"[Shot 1] Live-action, cinematic, {scene.strip()} "
        f"Create a continuous path from first frame to last frame. Duration {duration_seconds} seconds. Language context: {language}.\n\n"
        "overall_soundscape: Natural ambient sound aligned to visible actions and environment.\n\n"
        "non_diegetic_music: N/A"
    )


def build_minimax_h3_request(
    *,
    task: str,
    prompt: str,
    conditions: list[dict[str, Any]] | None = None,
    short_edge: int | None = None,
    aspect_ratio: str = "auto",
    duration_seconds: int = 10,
    seed: int = 0,
) -> dict[str, Any]:
    cfg = get_config().minimax_h3
    return {
        "task": task,
        "prompt": prompt,
        "conditions": conditions or [],
        "target": {
            "short_edge": int(short_edge or cfg.default_short_edge),
            "aspect_ratio": aspect_ratio,
            "duration_seconds": max(4, min(15, int(duration_seconds))),
        },
        "seed": int(seed),
    }


def inspect_runtime_contract(*, repo_path: str | None = None, out_path: str | None = None) -> dict[str, Any]:
    """Run the local inspection script logic when diffusers is available."""
    root = resolve_repo_path(repo_path)
    script = resolve_project_path(Path("scripts") / "inspect_minimax_h3_runtime_contract.py")
    if not script.exists():
        raise FileNotFoundError("scripts/inspect_minimax_h3_runtime_contract.py not found")
    import subprocess
    import sys

    out = resolve_project_path(out_path or "minimax_h3_runtime_contract.json")
    cmd = [sys.executable, str(script), "--repo", str(root), "--out", str(out)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    payload: dict[str, Any] = {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "command": cmd,
        "stdout": proc.stdout[-8000:],
        "stderr": proc.stderr[-8000:],
        "out_path": str(out),
    }
    if out.exists():
        payload["contract"] = _read_json(out)
    return payload
