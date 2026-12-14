from __future__ import annotations

from aml_engine.services.minimax_h3 import (
    build_fl2va_prompt,
    build_i2va_prompt,
    build_minimax_h3_request,
    build_t2va_prompt,
    local_capabilities,
)


def test_local_capabilities_reads_repo_contracts():
    caps = local_capabilities()
    assert caps["exists"] is True
    assert caps["model_index"]["_class_name"] == "MiniMaxH3ModularPipeline"
    assert caps["model_index"]["_blocks_class_name"] == "MiniMaxH3Blocks"
    c = caps["contracts"]
    assert c["text_embedding_dim"] == 5120
    assert c["video_latent_channels"] == 24
    assert c["audio_latent_channels"] == 32
    assert c["audio_sample_rate"] == 32000
    assert c["video_scheduler_shift"] == 12
    assert c["audio_scheduler_shift"] == 3
    assert c["transformer"]["patch_size"] == [1, 2, 2]
    assert c["transformer_ref_matches_transformer"] is True


def test_prompt_builders_include_key_markers():
    t2va = build_t2va_prompt(scene="a rainy street", duration_seconds=10)
    assert "integrated_multimodal_description" in t2va
    assert "overall_soundscape" in t2va
    i2va = build_i2va_prompt(scene="a cat looks up", duration_seconds=8)
    assert "<Picture 1>" in i2va
    fl2va = build_fl2va_prompt(scene="a door opens", duration_seconds=8)
    assert "8.00-second mark" in fl2va


def test_request_builder_clamps_duration_and_uses_defaults():
    req = build_minimax_h3_request(task="t2va", prompt="hello", duration_seconds=99)
    assert req["task"] == "t2va"
    assert req["target"]["duration_seconds"] == 15
    assert req["target"]["short_edge"] == 768
