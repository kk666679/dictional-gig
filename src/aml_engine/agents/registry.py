from __future__ import annotations

from dataclasses import dataclass, field

from aml_engine.agents.base import BaseAgent
from aml_engine.agents.graph_agent import GraphAnalysisAgent
from aml_engine.agents.investigation_agent import InvestigationAgent
from aml_engine.agents.rag_agent import RAGAgent
from aml_engine.agents.report_agent import SARReportAgent
from aml_engine.agents.triage_agent import TriageAgent
from aml_engine.mcp_server.toolsets import get_agent_tool_scope


@dataclass
class AgentRegistry:
    agents: dict[str, BaseAgent] = field(default_factory=dict)

    def register(self, agent: BaseAgent) -> None:
        self.agents[agent.name] = agent

    def get(self, name: str) -> BaseAgent:
        if name not in self.agents:
            raise KeyError(f"Unknown agent: {name}")
        return self.agents[name]

    def list(self) -> list[dict[str, object]]:
        out: list[dict[str, object]] = []
        for a in self.agents.values():
            scope = get_agent_tool_scope(a.name)
            out.append(
                {
                    "name": a.name,
                    "description": a.description,
                    "mcp_tool_scope": list(scope.allowed_tools),
                }
            )
        return out


def default_registry() -> AgentRegistry:
    reg = AgentRegistry()
    for agent in [TriageAgent(), GraphAnalysisAgent(), RAGAgent(), InvestigationAgent(), SARReportAgent()]:
        reg.register(agent)
    return reg
