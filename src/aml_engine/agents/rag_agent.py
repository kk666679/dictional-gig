from __future__ import annotations

from aml_engine.agents.base import AgentResult, AgentTask
from aml_engine.rag.pipeline import RAGPipeline


class RAGAgent:
    name: str = "rag_agent"
    description: str = "Answers case questions using retrieved evidence chunks with citations."

    def __init__(self):
        self.pipeline = RAGPipeline()

    def run(self, task: AgentTask) -> AgentResult:
        case_id = task.case_id or task.context.get("case_id")
        question = task.question or task.goal
        if not case_id:
            return AgentResult(self.name, False, "Missing case_id for RAG query.", warnings=["missing_case_id"])
        result = self.pipeline.answer(case_id=case_id, question=question, k=int(task.context.get("k", 5)))
        return AgentResult(
            agent=self.name,
            ok=True,
            summary=result.answer[:500],
            evidence=result.citations,
            data={"question": result.question, "answer": result.answer, "retrieved_count": len(result.retrieved)},
        )
