from __future__ import annotations

import json
from typing import Any

try:
    import redis  # type: ignore
except Exception:  # pragma: no cover
    redis = None

from aml_engine.core.config import get_config


class RedisCache:
    def __init__(self, url: str | None = None, prefix: str = "aml:"):
        cfg = get_config()
        self.url = url or cfg.workers.redis_url
        self.prefix = prefix
        self._client = None

    def _cli(self):
        if redis is None:
            return None
        if self._client is None:
            self._client = redis.Redis.from_url(self.url, decode_responses=True)
        return self._client

    def _k(self, key: str) -> str:
        return f"{self.prefix}{key}"

    def get_json(self, key: str) -> Any:
        cli = self._cli()
        if cli is None:
            return None
        val = cli.get(self._k(key))
        return json.loads(val) if val else None

    def set_json(self, key: str, value: Any, ttl_seconds: int = 300) -> bool:
        cli = self._cli()
        if cli is None:
            return False
        cli.setex(self._k(key), ttl_seconds, json.dumps(value, default=str))
        return True

    def delete(self, key: str) -> bool:
        cli = self._cli()
        if cli is None:
            return False
        return bool(cli.delete(self._k(key)))

    def ping(self) -> bool:
        cli = self._cli()
        if cli is None:
            return False
        try:
            return bool(cli.ping())
        except Exception:
            return False
