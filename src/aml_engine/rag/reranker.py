from __future__ import annotations

import re
from typing import Any


_WORD = re.compile(r"[A-Za-z0-9_]+")


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in _WORD.findall(text or "")}


def rerank(query: str, hits: list[dict[str, Any]], *, top_k: int = 5) -> list[dict[str, Any]]:
    """Deterministic reranker: blends semantic score with lexical overlap."""
    q = _tokens(query)
    scored: list[dict[str, Any]] = []
    for h in hits:
        content = str(h.get("content", ""))
        t = _tokens(content)
        overlap = (len(q & t) / len(q)) if q else 0.0
        semantic = float(h.get("score", 0.0) or 0.0)
        # semantic score is usually cosine [ -1,1 ] or [0,1]; overlap [0,1]
        combined = (0.75 * semantic) + (0.25 * overlap)
        item = dict(h)
        item["rerank_score"] = round(combined, 6)
        item["lexical_overlap"] = round(overlap, 6)
        scored.append(item)
    scored.sort(key=lambda x: (x.get("rerank_score", 0.0), x.get("score", 0.0)), reverse=True)
    return scored[: max(1, top_k)]
