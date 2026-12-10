from __future__ import annotations

import os

try:
    from celery import Celery  # type: ignore
except Exception:  # pragma: no cover
    Celery = None


def _redis_url() -> str:
    return os.getenv('AML_REDIS_URL', 'redis://localhost:6379/0')


celery_app = None
if Celery is not None:
    celery_app = Celery(
        'aml_engine',
        broker=_redis_url(),
        backend=_redis_url(),
        include=['aml_engine.workers.tasks'],
    )
    celery_app.conf.update(
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='UTC',
        enable_utc=True,
        task_track_started=True,
    )
