"""Audit sinks for MCP tool calls (optional JSONL)."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol


class AuditSink(Protocol):
    def record(self, event: dict[str, Any]) -> None: ...
    def close(self) -> None: ...


class NullAuditSink:
    def record(self, event: dict[str, Any]) -> None:
        return None

    def close(self) -> None:
        return None


class JsonlAuditSink:
    """Append-only JSONL audit trail. One record per line."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = threading.Lock()

    def record(self, event: dict[str, Any]) -> None:
        line = json.dumps(event, default=str, ensure_ascii=False)
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")

    def close(self) -> None:
        return None


def build_audit_sink(path: str | None) -> AuditSink:
    if not path:
        return NullAuditSink()
    return JsonlAuditSink(Path(path))


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
