from __future__ import annotations

from fastmcp import FastMCP

from ...settings import settings

try:
    from pgvector.asyncpg import register_vector  # type: ignore
    _HAS_PGVECTOR = True
except Exception:
    _HAS_PGVECTOR = False
    async def register_vector(_conn):  # type: ignore
        return None


vector_db_mcp = FastMCP("Vector Database")


async def _pool():
    import asyncpg  # optional dependency for standalone module server
    if _HAS_PGVECTOR:
        return await asyncpg.create_pool(settings.DATABASE_URL, init=register_vector)
    return await asyncpg.create_pool(settings.DATABASE_URL)


def _safe(table: str) -> str:
    if not table.replace("_", "").isalnum():
        raise ValueError(f"Invalid table name: {table!r}")
    return table


@vector_db_mcp.tool
async def create_vector_table(table: str, dim: int | None = None) -> dict:
    """Create a table with vector column + HNSW index."""
    t = _safe(table)
    d = dim or settings.EMBEDDING_DIM
    pool = await _pool()
    try:
        async with pool.acquire() as conn:
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            await conn.execute(f"""
                CREATE TABLE IF NOT EXISTS {t} (
                    id BIGSERIAL PRIMARY KEY,
                    content TEXT NOT NULL,
                    metadata JSONB DEFAULT '{{}}'::jsonb,
                    embedding vector({d})
                );
            """)
            await conn.execute(f"""
                CREATE INDEX IF NOT EXISTS {t}_hnsw
                ON {t} USING hnsw (embedding vector_cosine_ops);
            """)
    finally:
        await pool.close()
    return {"table": t, "dimension": d, "index": "hnsw"}


@vector_db_mcp.tool
async def upsert_vector(table: str, content: str, embedding: list[float],
                        metadata: dict | None = None) -> dict:
    """Insert a row into a vector table."""
    t = _safe(table)
    pool = await _pool()
    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                f"INSERT INTO {t} (content, metadata, embedding) "
                "VALUES ($1, $2, $3) RETURNING id",
                content, metadata or {}, embedding,
            )
    finally:
        await pool.close()
    return {"id": row["id"], "table": t}


@vector_db_mcp.tool
async def search_similar(table: str, embedding: list[float], top_k: int = 5) -> list[dict]:
    """Nearest-neighbour search on a vector table."""
    t = _safe(table)
    k = max(1, min(int(top_k), 100))
    pool = await _pool()
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                f"""SELECT id, content, metadata,
                           1 - (embedding <=> $1::vector) AS score
                    FROM {t}
                    ORDER BY embedding <=> $1::vector
                    LIMIT $2""",
                embedding, k,
            )
    finally:
        await pool.close()
    return [dict(r) for r in rows]


@vector_db_mcp.tool
async def create_pgai_vectorizer(source_table: str, content_column: str = "content",
                                 id_column: str = "id") -> dict:
    """Create a pgai vectorizer (requires pgai extension + worker)."""
    t = _safe(source_table)
    pool = await _pool()
    try:
        async with pool.acquire() as conn:
            await conn.execute("CREATE EXTENSION IF NOT EXISTS ai CASCADE;")
            await conn.execute(f"""
                SELECT ai.create_vectorizer(
                    source_table => '{t}'::regclass,
                    destination  => '{t}_embeddings',
                    embedding    => ai.embedding_openai(
                                       '{settings.EMBEDDING_MODEL}',
                                       {settings.EMBEDDING_DIM}
                                   ),
                    chunking     => ai.chunking_recursive_character_text_splitter(
                                       '{content_column}', 512, 50
                                   ),
                    formatting   => ai.formatting_python_template('{{ chunk }}'),
                    id_column_name => '{id_column}'
                );
            """)
    finally:
        await pool.close()
    return {"source_table": t, "destination": f"{t}_embeddings"}