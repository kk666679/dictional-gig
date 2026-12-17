from __future__ import annotations

from pathlib import Path
from typing import Any

from aml_engine.core.config import get_config

try:
    import aioboto3  # type: ignore
except Exception:  # pragma: no cover
    aioboto3 = None


class S3EvidenceStore:
    def __init__(self):
        cfg = get_config().storage
        self.enabled = cfg.s3_enabled
        self.bucket = cfg.s3_bucket
        self.region = cfg.s3_region
        self.endpoint_url = cfg.s3_endpoint_url or None

    async def upload_file(self, path: str | Path, key: str, metadata: dict[str, str] | None = None) -> dict[str, Any]:
        if not self.enabled:
            return {"status": "disabled", "key": key}
        if aioboto3 is None:
            raise RuntimeError("aioboto3 is not installed")
        session = aioboto3.Session()
        async with session.client("s3", region_name=self.region, endpoint_url=self.endpoint_url) as s3:
            extra = {"Metadata": metadata or {}}
            await s3.upload_file(str(path), self.bucket, key, ExtraArgs=extra)
        return {"status": "uploaded", "bucket": self.bucket, "key": key}

    async def put_bytes(self, data: bytes, key: str, content_type: str = "application/octet-stream") -> dict[str, Any]:
        if not self.enabled:
            return {"status": "disabled", "key": key}
        if aioboto3 is None:
            raise RuntimeError("aioboto3 is not installed")
        session = aioboto3.Session()
        async with session.client("s3", region_name=self.region, endpoint_url=self.endpoint_url) as s3:
            await s3.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)
        return {"status": "uploaded", "bucket": self.bucket, "key": key}
