from __future__ import annotations

from fastmcp import FastMCP

from ...settings import settings

aml_mcp = FastMCP("AML Compliance")


async def _pool():
    import asyncpg  # optional dependency for standalone module server
    return await asyncpg.create_pool(settings.DATABASE_URL)


@aml_mcp.tool
async def list_alerts(status: str = "open", limit: int = 20) -> list[dict]:
    """List AML alerts by status."""
    k = max(1, min(int(limit), 200))
    pool = await _pool()
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, entity_id, severity, status, created_at "
                "FROM aml_alerts WHERE status = $1 "
                "ORDER BY created_at DESC LIMIT $2",
                status, k,
            )
    finally:
        await pool.close()
    return [dict(r) for r in rows]


@aml_mcp.tool
async def get_alert(alert_id: int) -> dict | None:
    """Fetch a single alert with full details."""
    pool = await _pool()
    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM aml_alerts WHERE id = $1", int(alert_id)
            )
    finally:
        await pool.close()
    return dict(row) if row else None


@aml_mcp.tool
async def screen_entity(name: str) -> dict:
    """Screen a name against sanctions/PEP lists (adapter stub)."""
    return {
        "query": name,
        "matches": [],
        "provider": settings.SANCTIONS_PROVIDER,
        "note": "Adapter not configured; populate `matches` in the provider integration.",
    }


@aml_mcp.tool
async def draft_sar(alert_id: int) -> dict:
    """Generate a FinCEN-style SAR narrative draft for an alert."""
    from ..ai_gateway.server import generate_text, GenerateRequest
    alert = await get_alert(alert_id)
    if not alert:
        return {"error": f"Alert {alert_id} not found"}
    prompt = (
        "Draft a Suspicious Activity Report (FinCEN structure) narrative for "
        f"the following AML alert. Be concise, factual, and chronological. "
        f"Alert: {alert}"
    )
    result = await generate_text(GenerateRequest(prompt=prompt, temperature=0.1))
    return {"alert_id": alert_id, "draft": result.get("content", "")}