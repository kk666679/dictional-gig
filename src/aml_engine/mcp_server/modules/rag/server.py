from __future__ import annotations

from fastmcp import FastMCP
from pydantic import BaseModel

from ...settings import settings

try:
    from ..llm.server import embed_text
except Exception:  # optional module dependency
    async def embed_text(_text: str):  # type: ignore
        raise RuntimeError("LLM module embedding dependency unavailable")

try:
    from pgvector.asyncpg import register_vector  # type: ignore
    _HAS_PGVECTOR = True
except Exception:
    _HAS_PGVECTOR = False
    async def register_vector(_conn):  # type: ignore
        return None


rag_mcp = FastMCP("RAG")


class SearchRequest(BaseModel):
    query: str
    table: str = "documents"
    top_k: int = 5


async def _pool():
    import asyncpg  # optional dependency for standalone module server
    if _HAS_PGVECTOR:
        return await asyncpg.create_pool(settings.DATABASE_URL, init=register_vector)
    return await asyncpg.create_pool(settings.DATABASE_URL)


def _safe_table(t: str) -> str:
    if not t.replace("_", "").isalnum():
        raise ValueError(f"Invalid table: {t!r}")
    return t


@rag_mcp.tool
async def hybrid_search(req: SearchRequest) -> list[dict]:
    """Hybrid retrieval: pgvector cosine + Postgres FTS, fused with RRF."""
    t = _safe_table(req.table)
    k = max(1, min(int(req.top_k), 50))
    emb = await embed_text(req.query)
    pool = await _pool()
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(f"""
                WITH vector_hits AS (
                    SELECT id, content, 1 - (embedding <=> $1::vector) AS score
                    FROM {t}
                    ORDER BY embedding <=> $1::vector
                    LIMIT $2
                ),
                fts_hits AS (
                    SELECT id, content,
                           ts_rank_cd(to_tsvector('english', content),
                                      plainto_tsquery('english', $3)) AS score
                    FROM {t}
                    WHERE to_tsvector('english', content)
                          @@ plainto_tsquery('english', $3)
                    LIMIT $2
                ),
                fused AS (
                    SELECT id, content, SUM(score) AS rrf
                    FROM (SELECT * FROM vector_hits
                          UNION ALL
                          SELECT * FROM fts_hits) u
                    GROUP BY id, content
                )
                SELECT * FROM fused ORDER BY rrf DESC LIMIT $2
            """, emb, k, req.query)
    finally:
        await pool.close()
    return [dict(r) for r in rows]


@rag_mcp.tool
async def rag_answer(req: SearchRequest) -> dict:
    """Retrieve + generate an answer through the AI gateway."""
    from ..ai_gateway.server import generate_text, GenerateRequest
    docs = await hybrid_search(req)
    context = "\n\n".join(f"[{i+1}] {d['content']}" for i, d in enumerate(docs))
    prompt = (
        "Answer the question using ONLY the supplied context. "
        "If the context is insufficient, say so.\n\n"
        f"Context:\n{context}\n\nQuestion: {req.query}"
    )
    result = await generate_text(GenerateRequest(prompt=prompt))
    return {"answer": result.get("content", ""), "sources": docs}