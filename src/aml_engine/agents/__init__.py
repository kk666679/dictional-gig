"""Agent runtime, contracts, and role-specific AML agents."""

from aml_engine.agents.base import AgentResult, AgentTask, BaseAgent

__all__ = [
    "AgentResult",
    "AgentTask",
    "BaseAgent",
    "AgentRegistry",
    "default_registry",
    "MultiAgentOrchestrator",
]


def __getattr__(name: str):
    if name in ("AgentRegistry", "default_registry"):
        from aml_engine.agents.registry import AgentRegistry, default_registry

        return {"AgentRegistry": AgentRegistry, "default_registry": default_registry}[name]
    if name == "MultiAgentOrchestrator":
        from aml_engine.agents.multi_agent import MultiAgentOrchestrator

        return MultiAgentOrchestrator
    raise AttributeError(name)
