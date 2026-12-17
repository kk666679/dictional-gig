from __future__ import annotations

__all__ = ["create_server", "main", "mcp", "get_server_settings", "resolve_tool_scope", "settings"]


def __getattr__(name: str):
    if name == "get_server_settings":
        from .settings import get_server_settings

        return get_server_settings
    if name == "settings":
        from .settings import settings

        return settings
    if name == "resolve_tool_scope":
        from .toolsets import resolve_tool_scope

        return resolve_tool_scope
    if name in {"create_server", "main", "mcp"}:
        from .server import create_server, main, mcp

        mapping = {"create_server": create_server, "main": main, "mcp": mcp}
        return mapping[name]
    raise AttributeError(name)
