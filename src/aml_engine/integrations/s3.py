from __future__ import annotations

import os
from pathlib import Path
from typing import Any

try:
    import aioboto3  # type: ignore
except Exception:  # pragma: no cover
    aioboto3 = None


class S3EvidenceStore:
    def __init__(self):
        self.enabled = os.getenv('AML_S3_ENABLED', '0') == '1'
        self.bucket = os.getenv('AML_S3_BUCKET', 'aml-evidence')
        self.region = os.getenv('AML_S3_REGION', 'ap-southeast-1')
        self.endpoint_url = os.getenv('AML_S3_ENDPOINT_URL')

    async def upload_file(self, path: str | Path, key: str, metadata: dict[str, str] | None = None) -> dict[str, Any]:
        if not self.enabled:
            return {'status': 'disabled', 'key': key}
        if aioboto3 is None:
            raise RuntimeError('aioboto3 is not installed')
        session = aioboto3.Session()
        async with session.client('s3', region_name=self.region, endpoint_url=self.endpoint_url) as s3:
            extra = {'Metadata': metadata or {}}
            await s3.upload_file(str(path), self.bucket, key, ExtraArgs=extra)
        return {'status': 'uploaded', 'bucket': self.bucket, 'key': key}

    async def put_bytes(self, data: bytes, key: str, content_type: str = 'application/octet-stream') -> dict[str, Any]:
        if not self.enabled:
            return {'status': 'disabled', 'key': key}
        if aioboto3 is None:
            raise RuntimeError('aioboto3 is not installed')
        session = aioboto3.Session()
        async with session.client('s3', region_name=self.region, endpoint_url=self.endpoint_url) as s3:
            await s3.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)
        return {'status': 'uploaded', 'bucket': self.bucket, 'key': key}
