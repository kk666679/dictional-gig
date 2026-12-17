from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Any


class AssistantAskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=4000)
    case_id: str | None = None
    entity_id: str | None = None
    use_rag: bool = True
    use_agents: bool = True


class AssistantResponse(BaseModel):
    question: str
    answer: str
    evidence: list[Any] = Field(default_factory=list)
    sources: list[dict[str, Any]] = Field(default_factory=list)
    agent_plan: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    disclaimer: str
    snapshot: dict[str, Any] = Field(default_factory=dict)
    llm_enabled: bool = False
