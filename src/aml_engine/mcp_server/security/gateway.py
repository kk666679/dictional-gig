from __future__ import annotations

from dataclasses import dataclass

from aml_engine.agentic.enforcement import evaluate_mcp_access


@dataclass(frozen=True)
class AuthorizedContext:
    role: str
    org_id: str
    actor: str


class SecurityGateway:
    @staticmethod
    def authorize(*, role: str, org_id: str, actor: str, tool_name: str) -> AuthorizedContext:
        decision = evaluate_mcp_access(role, tool_name)
        if not decision.allowed:
            raise PermissionError(decision.reason)
        if not org_id.strip():
            raise PermissionError("tenant scope required")
        if not actor.strip():
            raise PermissionError("actor identity required")
        return AuthorizedContext(role=role.strip(), org_id=org_id.strip(), actor=actor.strip())
