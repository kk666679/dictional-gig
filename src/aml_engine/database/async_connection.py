from __future__ import annotations

import os
from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from aml_engine.core.config import get_config


@lru_cache(maxsize=1)
def get_async_engine():
    url = os.getenv('AML_ASYNC_DATABASE_URL')
    if not url:
        # derive from sync url
        sync = get_config().app.database_url
        if sync.startswith('sqlite:///'):
            url = sync.replace('sqlite:///', 'sqlite+aiosqlite:///', 1)
        elif sync.startswith('postgresql+psycopg://'):
            url = sync.replace('postgresql+psycopg://', 'postgresql+asyncpg://', 1)
        else:
            url = sync
    connect_args = {'check_same_thread': False} if url.startswith('sqlite') else {}
    return create_async_engine(url, future=True, echo=False, connect_args=connect_args)


def get_async_session_factory():
    return async_sessionmaker(bind=get_async_engine(), expire_on_commit=False, class_=AsyncSession)
