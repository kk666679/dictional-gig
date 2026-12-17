"""Structured agent/tool action audit log (blueprint Layer 1/2).

Writes to :class:`~aml_engine.database.models_agent.AgentActionLogModel`. Use from
agentic primitives, MCP wrappers, and orchestration steps so compliance can answer
"what actions were taken?" from the database, not model transcripts.

Policy (see ``agentic.require_action_log`` in config):
- **Advisory (default rollout)**: if the DB write fails and strict is not requested,
  the error is swallowed after structured logging; callers may continue.
- **Strict**: if ``strict=True`` (or env/config requires it for the call site),
  persist failures are re-raised so the caller can fail closed.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.exc import SQLAlchemyError

from aml_engine.core.config import get_config

logger = logging.getLogger(__name__)

MAX_SUMMARY_CHARS = 8000
MAX_EVIDENCE_ITEMS = 50


def _truncate_summary(obj: Any, limit: int = MAX_SUMMARY_CHARS) -> Any:
    if obj is None:
        return {}
    if isinstance(obj, str):
        return obj[:limit] + ("…(truncated)" if len(obj) > limit else "")
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for i, (k, v) in enumerate(obj.items()):
            if i >= 200:
                out["_truncated_keys"] = True
                break
            out[str(k)[:256]] = _truncate_summary(v, limit=min(2000, limit))
        return out
    if isinstance(obj, (list, tuple)):
        arr = list(obj)[:MAX_EVIDENCE_ITEMS]
        return [_truncate_summary(x, limit=min(2000, limit)) for x in arr]
    return obj


def _normalize_evidence_refs(evidence_refs: Any) -> dict[str, Any]:
    if evidence_refs is None:
        return {"refs": []}
    if isinstance(evidence_refs, dict):
        return _truncate_summary(evidence_refs)  # type: ignore[return-value]
    if isinstance(evidence_refs, (list, tuple)):
        trimmed = list(evidence_refs)[:MAX_EVIDENCE_ITEMS]
        return {"refs": _truncate_summary(trimmed)}
    return {"refs": [_truncate_summary(str(evidence_refs))]}


def log_agent_action(
    *,
    org_id: str = "default",
    correlation_id: str | None = None,
    agent_role: str,
    tool_name: str,
    status: str = "ok",
    input_summary: Any = None,
    output_summary: Any = None,
    evidence_refs: Any = None,
    actor: str = "system",
    strict: bool | None = None,
) -> bool:
    """Persist an agent/tool action row. Returns True if written, False if skipped/failed in advisory mode.

    ``strict=None`` defers to ``agentic.require_action_log`` in config (treated as
    "expect logging"; failures are logged and return False). Pass ``strict=True`` to
    raise on persistence errors (fail closed for that call).
    """
    cfg = get_config()
    require = cfg.agentic.require_action_log
    if strict is None:
        strict = bool(require)

    try:
        from aml_engine.database.connection import session_scope
        from aml_engine.database.models_agent import AgentActionLogModel

        inp = _truncate_summary(input_summary)
        out = _truncate_summary(output_summary)
        ev = _normalize_evidence_refs(evidence_refs)

        with session_scope() as s:
            s.add(
                AgentActionLogModel(
                    org_id=str(org_id or "default")[:64],
                    correlation_id=(str(correlation_id)[:128] if correlation_id else None),
                    agent_role=str(agent_role)[:64],
                    tool_name=str(tool_name)[:128],
                    status=str(status)[:32],
                    input_summary=inp if isinstance(inp, dict) else {"value": inp},
                    output_summary=out if isinstance(out, dict) else {"value": out},
                    evidence_refs=ev,
                    actor=str(actor)[:128],
                )
            )
        return True
    except SQLAlchemyError as exc:
        logger.warning(
            "agent_action_log_failed",
            extra={
                "tool_name": tool_name,
                "agent_role": agent_role,
                "status": status,
                "strict": strict,
                "error_type": type(exc).__name__,
            },
        )
        if strict:
            raise
        return False
    except Exception as exc:
        logger.warning(
            "agent_action_log_failed_unexpected",
            extra={
                "tool_name": tool_name,
                "agent_role": agent_role,
                "status": status,
                "strict": strict,
                "error_type": type(exc).__name__,
            },
        )
        if strict:
            raise
        return False
