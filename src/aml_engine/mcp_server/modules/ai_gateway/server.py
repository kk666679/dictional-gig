from __future__ import annotations
from typing import Optional
import httpx
from fastmcp import FastMCP
from pydantic import BaseModel, Field
from ...settings import settings

ai_gateway_mcp = FastMCP("AI Gateway")


class GenerateRequest(BaseModel):
    prompt: str = Field(..., description="User prompt text")
    model: Optional[str] = Field(None, description="Override model name")
    system: Optional[str] = Field(None, description="Optional system prompt")
    temperature: float = 0.2
    max_tokens: int = 1024


@ai_gateway_mcp.tool
async def generate_text(req: GenerateRequest) -> dict:
    """Route a chat completion to the configured provider."""
    model = req.model or settings.DEFAULT_MODEL
    messages = []
    if req.system:
        messages.append({"role": "system", "content": req.system})
    messages.append({"role": "user", "content": req.prompt})
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(
            f"{settings.OPENAI_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={
                "model": model,
                "messages": messages,
                "temperature": req.temperature,
                "max_tokens": req.max_tokens,
            },
        )
        r.raise_for_status()
        data = r.json()
    return {
        "model": data.get("model", model),
        "content": data["choices"][0]["message"]["content"],
        "usage": data.get("usage", {}),
    }


@ai_gateway_mcp.tool
async def list_models() -> list[str]:
    """Return common supported model identifiers."""
    return ["gpt-4o-mini", "gpt-4o", "claude-3-5-sonnet", "text-embedding-3-small"]