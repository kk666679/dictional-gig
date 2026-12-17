from __future__ import annotations
import httpx
from fastmcp import FastMCP
from ...settings import settings

llm_mcp = FastMCP("LLM Services")


async def embed_text(text: str, model: str | None = None) -> list[float]:
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(
            f"{settings.OPENAI_BASE_URL}/embeddings",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={"input": text, "model": model or settings.EMBEDDING_MODEL},
        )
        r.raise_for_status()
        return r.json()["data"][0]["embedding"]


@llm_mcp.tool
async def embed(text: str, model: str | None = None) -> list[float]:
    """Generate an embedding vector for a single text."""
    return await embed_text(text, model)


@llm_mcp.tool
async def embed_batch(texts: list[str], model: str | None = None) -> list[list[float]]:
    """Generate embeddings for a batch of texts."""
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(
            f"{settings.OPENAI_BASE_URL}/embeddings",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={"input": texts, "model": model or settings.EMBEDDING_MODEL},
        )
        r.raise_for_status()
        return [item["embedding"] for item in r.json()["data"]]