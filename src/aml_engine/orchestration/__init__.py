"""Orchestration role cards and plans (blueprint).

This package contains role metadata scaffolding. Runtime multi-agent execution is
implemented in ml_engine.agents.multi_agent.MultiAgentOrchestrator.
"""

from __future__ import annotations

from aml_engine.orchestration.roles import DEFAULT_ROLE_CARDS, AgentRoleCard, OrchestrationPlan

__all__ = ["AgentRoleCard", "DEFAULT_ROLE_CARDS", "OrchestrationPlan"]
