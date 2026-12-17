from __future__ import annotations

from typing import Any


def chunk_text(text: str, *, chunk_size: int = 500, overlap: int = 80, source_name: str = "text") -> list[dict[str, Any]]:
    """Simple deterministic chunker with overlap for evidence retrieval."""
    normalized = " ".join((text or "").split())
    if not normalized:
        return []
    if len(normalized) <= chunk_size:
        return [{"source_name": source_name, "chunk_index": 0, "content": normalized}]
    chunks: list[dict[str, Any]] = []
    start = 0
    idx = 0
    step = max(1, chunk_size - overlap)
    while start < len(normalized):
        piece = normalized[start:start + chunk_size].strip()
        if piece:
            chunks.append({"source_name": source_name, "chunk_index": idx, "content": piece})
            idx += 1
        start += step
    return chunks
