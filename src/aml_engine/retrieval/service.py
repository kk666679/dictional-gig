from __future__ import annotations

import json
import math
import os
from typing import Any

from sqlalchemy import select, text

from aml_engine.core.config import get_config
from aml_engine.database.connection import get_engine, session_scope
from aml_engine.database.models import Base
from aml_engine.database.vector_models import EvidenceEmbeddingModel
from aml_engine.retrieval.embedder import get_embedder
from aml_engine.security.pii import PIIScrubber


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return dot / (na * nb)


def _maybe_redact(text: str) -> tuple[str, list[dict[str, Any]]]:
    cfg = get_config()
    if not cfg.pii.enabled:
        return text, []
    scrubber = PIIScrubber(enabled=cfg.pii.enabled, use_presidio=cfg.pii.use_presidio)
    result = scrubber.redact(text, placeholder_template=cfg.pii.placeholder_template)
    return result.redacted_text, result.findings


def _vector_literal(values: list[float]) -> str:
    # pgvector literal format: [1,2,3]
    return "[" + ",".join(f"{float(v):.8f}" for v in values) + "]"


def _table_columns() -> set[str]:
    engine = get_engine()
    try:
        insp = __import__("sqlalchemy").inspect(engine)
        if "evidence_embeddings" not in set(insp.get_table_names()):
            return set()
        return {c["name"] for c in insp.get_columns("evidence_embeddings")}
    except Exception:
        return set()


def pgai_status() -> dict[str, Any]:
    """Best-effort pgvector/pgai readiness status (safe on SQLite)."""
    engine = get_engine()
    status: dict[str, Any] = {
        "dialect": engine.dialect.name,
        "vector_extension": False,
        "ai_extension": False,
        "pgai_extension": False,
        "embedding_column": False,
        "embedding_json_column": False,
        "table_present": False,
    }
    if engine.dialect.name != "postgresql":
        return status
    try:
        with engine.begin() as conn:
            status["table_present"] = bool(
                conn.execute(sa_text("SELECT to_regclass('public.evidence_embeddings') IS NOT NULL")).scalar()
            )
            status["vector_extension"] = bool(
                conn.execute(sa_text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname='vector')")).scalar()
            )
            status["ai_extension"] = bool(
                conn.execute(sa_text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname='ai')")).scalar()
            )
            status["pgai_extension"] = bool(
                conn.execute(sa_text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname='pgai')")).scalar()
            )
            cols = conn.execute(
                sa_text(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema='public' AND table_name='evidence_embeddings'
                    """
                )
            ).fetchall()
            names = {r[0] for r in cols}
            status["embedding_column"] = "embedding" in names
            status["embedding_json_column"] = "embedding_json" in names
    except Exception:
        # Keep status best-effort; callers should not fail on diagnostics.
        return status
    return status


def sa_text(sql: str):
    return text(sql)


def index_evidence(case_id: str, source_name: str, chunks: list[dict[str, Any]], embedder=None, *, redact_pii: bool | None = None) -> int:
    emb = embedder or get_embedder()
    rows = 0
    cols = _table_columns()
    use_pgvector = "embedding" in cols and get_engine().dialect.name == "postgresql"

    with session_scope() as s:
        for ch in chunks:
            content = str(ch.get("content", ""))
            if redact_pii is None:
                content, _ = _maybe_redact(content)
            elif redact_pii:
                cfg = get_config()
                scrubber = PIIScrubber(enabled=True, use_presidio=cfg.pii.use_presidio)
                content = scrubber.redact(content, placeholder_template=cfg.pii.placeholder_template).redacted_text

            vec = emb.embed(content)
            row = EvidenceEmbeddingModel(
                case_id=case_id,
                source_name=source_name,
                chunk_index=int(ch.get("chunk_index", rows)),
                content=content,
                embedding_json=vec,
            )
            s.add(row)
            s.flush()

            # Dual-write native pgvector column when present.
            if use_pgvector:
                try:
                    s.execute(
                        text(
                            "UPDATE evidence_embeddings "
                            "SET embedding = CAST(:vec AS vector) "
                            "WHERE id = :id"
                        ),
                        {"vec": _vector_literal(vec), "id": row.id},
                    )
                except Exception:
                    # Fall back silently to JSON-only storage.
                    pass
            rows += 1
    return rows


def search_evidence(case_id: str, query: str, k: int = 5, embedder=None) -> list[dict[str, Any]]:
    emb = embedder or get_embedder()
    qv = emb.embed(query)
    engine = get_engine()

    # Prefer native pgvector similarity on Postgres when available.
    if engine.dialect.name == "postgresql":
        cols = _table_columns()
        if "embedding" in cols:
            try:
                with session_scope() as s:
                    rows = s.execute(
                        text(
                            """
                            SELECT id, case_id, source_name, chunk_index, content,
                                   (1 - (embedding <=> CAST(:q AS vector))) AS score
                            FROM evidence_embeddings
                            WHERE case_id = :case_id AND embedding IS NOT NULL
                            ORDER BY embedding <=> CAST(:q AS vector)
                            LIMIT :k
                            """
                        ),
                        {"q": _vector_literal(qv), "case_id": case_id, "k": max(1, k)},
                    ).mappings().all()
                    if rows:
                        return [
                            {
                                "id": r["id"],
                                "case_id": r["case_id"],
                                "source_name": r["source_name"],
                                "chunk_index": r["chunk_index"],
                                "content": r["content"],
                                "score": round(float(r["score"] or 0.0), 6),
                                "engine": "pgvector",
                            }
                            for r in rows
                        ]
            except Exception:
                # Fall through to JSON cosine search.
                pass

    with session_scope() as s:
        rows = s.scalars(select(EvidenceEmbeddingModel).where(EvidenceEmbeddingModel.case_id == case_id)).all()
        scored = []
        for r in rows:
            vec = r.embedding_json or []
            score = _cosine(qv, list(vec)) if vec else 0.0
            scored.append({
                "id": r.id,
                "case_id": r.case_id,
                "source_name": r.source_name,
                "chunk_index": r.chunk_index,
                "content": r.content,
                "score": round(float(score), 6),
                "engine": "json-cosine",
            })
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[: max(1, k)]
