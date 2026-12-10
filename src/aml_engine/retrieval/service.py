from __future__ import annotations

import json
import math
from typing import Any

from sqlalchemy import select

from aml_engine.database.connection import session_scope
from aml_engine.database.models import Base
from aml_engine.database.vector_models import EvidenceEmbeddingModel
from aml_engine.retrieval.embedder import get_embedder


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x*y for x, y in zip(a, b))
    na = math.sqrt(sum(x*x for x in a)) or 1.0
    nb = math.sqrt(sum(x*x for x in b)) or 1.0
    return dot / (na * nb)


def index_evidence(case_id: str, source_name: str, chunks: list[dict[str, Any]], embedder=None) -> int:
    emb = embedder or get_embedder()
    rows = 0
    with session_scope() as s:
        for ch in chunks:
            content = str(ch.get('content', ''))
            vec = emb.embed(content)
            s.add(EvidenceEmbeddingModel(
                case_id=case_id,
                source_name=source_name,
                chunk_index=int(ch.get('chunk_index', rows)),
                content=content,
                embedding_json=vec,
            ))
            rows += 1
    return rows


def search_evidence(case_id: str, query: str, k: int = 5, embedder=None) -> list[dict[str, Any]]:
    emb = embedder or get_embedder()
    qv = emb.embed(query)
    with session_scope() as s:
        rows = s.scalars(select(EvidenceEmbeddingModel).where(EvidenceEmbeddingModel.case_id == case_id)).all()
        scored = []
        for r in rows:
            vec = r.embedding_json or []
            score = _cosine(qv, list(vec)) if vec else 0.0
            scored.append({
                'id': r.id,
                'case_id': r.case_id,
                'source_name': r.source_name,
                'chunk_index': r.chunk_index,
                'content': r.content,
                'score': round(float(score), 6),
            })
        scored.sort(key=lambda x: x['score'], reverse=True)
        return scored[: max(1, k)]
