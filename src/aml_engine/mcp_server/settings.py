"""MCP server runtime settings resolved from environment / .env."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from aml_engine.core.config import get_config


def _env(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    try:
        return int(value)
    except ValueError:
        return default


@dataclass(frozen=True)
class MCPServerSettings:
    server_name: str
    transport: str
    host: str
    port: int
    log_level: str
    default_role: str
    default_actor: str
    default_org: str
    init_db: bool
    profile: str
    audit_log_path: str
    max_tool_arg_chars: int
    mask_error_details: bool
    enable_guardrails: bool
    project_root: Path

    @property
    def is_stdio(self) -> bool:
        return self.transport.strip().lower() == "stdio"

    def to_safe_dict(self) -> dict[str, object]:
        return {
            "server_name": self.server_name,
            "transport": self.transport,
            "host": self.host,
            "port": self.port,
            "log_level": self.log_level,
            "default_role": self.default_role,
            "default_actor": self.default_actor,
            "default_org": self.default_org,
            "init_db": self.init_db,
            "profile": self.profile,
            "audit_log_enabled": bool(self.audit_log_path),
            "max_tool_arg_chars": self.max_tool_arg_chars,
            "mask_error_details": self.mask_error_details,
            "enable_guardrails": self.enable_guardrails,
        }


def get_server_settings(*, project_root: Path | None = None) -> MCPServerSettings:
    cfg = get_config()
    root = project_root or Path(__file__).resolve().parents[3]
    return MCPServerSettings(
        server_name=_env("AML_MCP_SERVER_NAME", "aml-transaction-intelligence"),
        transport=_env("AML_MCP_TRANSPORT", "stdio"),
        host=_env("AML_MCP_HOST", "127.0.0.1"),
        port=_env_int("AML_MCP_PORT", 8765),
        log_level=_env("AML_MCP_LOG_LEVEL", "INFO").upper(),
        default_role=_env("AML_MCP_ROLE", "mcp_client"),
        default_actor=_env("AML_MCP_ACTOR", "mcp"),
        default_org=_env("AML_MCP_ORG_ID", cfg.app.default_org or "default"),
        init_db=_env_bool("AML_MCP_INIT_DB", True),
        profile=_env("AML_MCP_PROFILE", "all").strip().lower() or "all",
        audit_log_path=_env("AML_MCP_AUDIT_LOG", ""),
        max_tool_arg_chars=_env_int("AML_MCP_MAX_ARG_CHARS", 100_000),
        mask_error_details=_env_bool("AML_MCP_MASK_ERRORS", True),
        enable_guardrails=_env_bool("AML_MCP_GUARDRAILS_ENABLED", True),
        project_root=root,
    )
