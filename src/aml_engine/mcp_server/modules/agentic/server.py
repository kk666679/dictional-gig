from __future__ import annotations
from fastmcp import FastMCP

agentic_mcp = FastMCP("Agentic Orchestration")


@agentic_mcp.tool
async def plan_aml_investigation(entity_id: str) -> dict:
    """Return a step-by-step investigation plan for an entity."""
    return {
        "entity_id": entity_id,
        "steps": [
            {"id": "profile", "tool": "kg.run_cypher",
             "args": {"query": "MATCH (e {id:$id}) RETURN e",
                      "params": {"id": entity_id}}},
            {"id": "screen",  "tool": "aml.screen_entity",
             "args": {"name": entity_id}},
            {"id": "risk",    "tool": "ml.predict_fraud",
             "args": {"features": {}}},
            {"id": "explain", "tool": "ml.explain_prediction",
             "args": {"features": {}, "top_k": 5}},
            {"id": "sar",     "tool": "aml.draft_sar",
             "args": {"alert_id": None}},
        ],
    }


@agentic_mcp.tool
async def suggest_next_step(completed: list[str], entity_id: str) -> dict:
    """Given completed step ids, suggest the next step in the plan."""
    plan = await plan_aml_investigation(entity_id)
    for step in plan["steps"]:
        if step["id"] not in completed:
            return step
    return {"done": True}