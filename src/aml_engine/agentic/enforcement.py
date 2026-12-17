"""Minimal agentic policy checks for MCP/API entry points.

If ``agentic.primitives_enabled`` is false, calls are still allowed (legacy
behavior) to avoid breaking existing integrations; set the flag to enforce
stricter flows. When enabled, unknown roles or unknown primitives are denied.
"""

from __future__ import annotations

from dataclasses import dataclass

from aml_engine.agentic.policy import PRIMITIVE_NAMES, is_allowed as _policy_is_allowed, resolve_primitive_name
from aml_engine.core.config import get_config


@dataclass(frozen=True)
class EnforcementDecision:
    allowed: bool
    role: str
    requested: str
    primitive: str
    reason: str

    def to_dict(self) -> dict[str, object]:
        return {
            "allowed": self.allowed,
            "role": self.role,
            "requested": self.requested,
            "primitive": self.primitive,
            "reason": self.reason,
        }


def evaluate_mcp_access(role: str | None, tool_name: str) -> EnforcementDecision:
    cfg = get_config()
    requested = str(tool_name or "").strip()
    r = (role or "mcp_client").strip() or "mcp_client"
    primitive = resolve_primitive_name(requested)
    if not cfg.agentic.primitives_enabled:
        return EnforcementDecision(True, r, requested, primitive, "agentic_primitives_disabled_legacy_allow")
    if primitive not in PRIMITIVE_NAMES:
        return EnforcementDecision(False, r, requested, primitive, "unknown_primitive")
    if not _policy_is_allowed(r, primitive):
        return EnforcementDecision(False, r, requested, primitive, "role_not_allowed")
    return EnforcementDecision(True, r, requested, primitive, "allowed")


def enforce_mcp_role(role: str | None, tool_name: str) -> bool:
    return evaluate_mcp_access(role, tool_name).allowed
