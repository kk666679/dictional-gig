from __future__ import annotations

import threading
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class FederatedServer:
    name: str
    endpoint: str
    capabilities: tuple[str, ...]
    healthy: bool
    last_seen: float
    org_id: str


class ServerRegistry:
    def __init__(self) -> None:
        self._servers: dict[tuple[str, str], FederatedServer] = {}
        self._lock = threading.Lock()

    def register(self, *, org_id: str, name: str, endpoint: str, capabilities: list[str], healthy: bool = True) -> dict:
        key = (org_id, name)
        with self._lock:
            row = FederatedServer(
                name=name,
                endpoint=endpoint,
                capabilities=tuple(sorted(set(capabilities))),
                healthy=healthy,
                last_seen=time.time(),
                org_id=org_id,
            )
            self._servers[key] = row
        return self._serialize(row)

    def discover(self, *, org_id: str, capability: str | None = None) -> list[dict]:
        with self._lock:
            rows = [
                row for (row_org, _), row in self._servers.items()
                if row_org == org_id
                and (capability is None or capability in row.capabilities)
            ]
        return [self._serialize(row) for row in sorted(rows, key=lambda x: x.name)]

    def mark_health(self, *, org_id: str, name: str, healthy: bool) -> dict | None:
        key = (org_id, name)
        with self._lock:
            row = self._servers.get(key)
            if not row:
                return None
            updated = FederatedServer(**{**row.__dict__, "healthy": healthy, "last_seen": time.time()})
            self._servers[key] = updated
            return self._serialize(updated)

    @staticmethod
    def _serialize(row: FederatedServer) -> dict:
        return {
            "name": row.name,
            "endpoint": row.endpoint,
            "capabilities": list(row.capabilities),
            "healthy": row.healthy,
            "last_seen": row.last_seen,
            "org_id": row.org_id,
        }
