from __future__ import annotations

import json

from aml_engine.agents.base import AgentTask
from aml_engine.agents.multi_agent import MultiAgentOrchestrator
from aml_engine.core.config import get_config
from aml_engine.database.connection import reset_engine
from aml_engine.database.init import init_db
from aml_engine.rag.pipeline import RAGPipeline
from aml_engine.mcp_server.server import _call_primitive
from aml_engine.agentic.services import primitive_list_cases


def main() -> None:
    get_config.cache_clear()
    reset_engine()
    init_db()

    rag = RAGPipeline(redact_pii=False)
    rag.ingest_text(
        case_id="CASE-DEMO-001",
        source_name="analyst_note.txt",
        text=(
            "Customer A transferred RM 9500 to a suspected gambling merchant M-889. "
            "Within 20 minutes funds moved onward to e-commerce account C-ECOM-002. "
            "Source of funds documents were missing."
        ),
    )
    rag_answer = rag.answer(case_id="CASE-DEMO-001", question="Why is this case suspicious?", k=3)

    orch = MultiAgentOrchestrator()
    result = orch.run(AgentTask(goal="draft str narrative", entity_id="C-GAMB-001", case_id="CASE-DEMO-001", context={"actor": "demo_user", "snapshot": {"source": "demo"}}))

    mcp_cases = _call_primitive("list_cases", primitive_list_cases, limit=5)
    print(json.dumps({
        "rag": rag_answer.to_dict(),
        "multi_agent": result.to_dict(),
        "mcp_read_primitive_example": mcp_cases,
    }, indent=2, default=str))


if __name__ == "__main__":
    main()
