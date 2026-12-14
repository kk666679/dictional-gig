from __future__ import annotations
from fastmcp import FastMCP
from ...settings import settings

kg_mcp = FastMCP("Knowledge Graph")
_driver = None


def _get_driver():
    global _driver
    if _driver is None:
        from neo4j import AsyncGraphDatabase  # lazy import
        _driver = AsyncGraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        )
    return _driver


@kg_mcp.tool
async def run_cypher(query: str, params: dict | None = None) -> list[dict]:
    """Execute a read-only Cypher query."""
    driver = _get_driver()
    async with driver.session() as session:
        result = await session.run(query, params or {})
        return [r.data() async for r in result]


@kg_mcp.tool
async def find_paths(start_id: str, end_id: str, max_depth: int = 5) -> list[dict]:
    """Find shortest paths between two nodes keyed by `id`."""
    depth = max(1, min(int(max_depth), 10))
    q = f"""
        MATCH (a {{id: $start}}), (b {{id: $end}}),
              p = shortestPath((a)-[*..{depth}]-(b))
        RETURN p
    """
    return await run_cypher(q, {"start": start_id, "end": end_id})


@kg_mcp.tool
async def get_schema() -> dict:
    """Inspect labels, relationship types, and property keys."""
    driver = _get_driver()
    async with driver.session() as session:
        labels = await (await session.run("CALL db.labels()")).data()
        rels   = await (await session.run("CALL db.relationshipTypes()")).data()
        props  = await (await session.run("CALL db.propertyKeys()")).data()
    return {"labels": labels, "relationships": rels, "properties": props}