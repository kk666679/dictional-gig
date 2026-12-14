import argparse
import inspect
import json
from pathlib import Path


def _sig(obj):
    target = obj
    if hasattr(obj, "forward") and callable(obj.forward):
        target = obj.forward
    try:
        return str(inspect.signature(target))
    except (TypeError, ValueError):
        return "unavailable"


def _cls(obj):
    return f"{type(obj).__module__}.{type(obj).__name__}"


def _component_entry(component):
    entry = {"class": _cls(component)}
    if callable(component):
        entry["signature"] = _sig(component)
    cfg = getattr(component, "config", None)
    if cfg is not None:
        # Keep only small, contract-relevant config fields when present.
        keep = {}
        for key in (
            "in_channels",
            "out_channels",
            "latent_channels",
            "patch_size",
            "num_layers",
            "num_attention_heads",
            "attention_head_dim",
            "hidden_size",
            "text_dim",
            "audio_in_channels",
            "ffn_dim",
            "sample_rate",
            "shift",
        ):
            value = getattr(cfg, key, None)
            if value is not None:
                keep[key] = value
        if keep:
            entry["config"] = keep
    return entry


def _walk_blocks(blocks, prefix=""):
    rows = []
    name = prefix or "blocks"
    row = {
        "name": name,
        "class": _cls(blocks),
        "call_signature": _sig(blocks),
    }
    sub_blocks = getattr(blocks, "sub_blocks", None)
    if isinstance(sub_blocks, dict):
        row["sub_blocks"] = list(sub_blocks.keys())
        rows.append(row)
        for key, value in sub_blocks.items():
            child_prefix = f"{name}.{key}" if prefix else str(key)
            rows.extend(_walk_blocks(value, child_prefix))
    else:
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description="Inspect MiniMax-H3 modular pipeline runtime contract.")
    parser.add_argument("--repo", default="MiniMaxAI/MiniMax-H3", help="HF repo ID or local model path")
    parser.add_argument("--out", default="minimax_h3_runtime_contract.json", help="Output JSON path")
    parser.add_argument("--no-trust-remote-code", action="store_true")
    args = parser.parse_args()

    from diffusers import ModularPipeline

    pipe = ModularPipeline.from_pretrained(
        args.repo,
        trust_remote_code=not args.no_trust_remote_code,
    )

    report = {
        "repo": args.repo,
        "pipeline_class": _cls(pipe),
        "pipeline_call": str(inspect.signature(pipe.__call__)),
        "blocks_class": _cls(pipe.blocks),
        "blocks_call": _sig(pipe.blocks),
        "components": {},
        "blocks": _walk_blocks(pipe.blocks),
    }

    for name in (
        "text_encoder",
        "tokenizer",
        "processor",
        "vae",
        "audio_vae",
        "transformer",
        "transformer_ref",
        "scheduler",
        "audio_scheduler",
    ):
        component = getattr(pipe, name, None)
        if component is None:
            continue
        report["components"][name] = _component_entry(component)

    out = Path(args.out)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
