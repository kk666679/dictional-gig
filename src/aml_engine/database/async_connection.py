from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from aml_engine.core.config import get_config


def _derive_async_url(sync_url: str) -> str:
    if sync_url.startswith("sqlite:///"):
        return sync_url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
    if sync_url.startswith("postgresql+psycopg://"):
        return sync_url.replace("postgresql+psycopg://", "postgresql+asyncpg://", 1)
    return sync_url


def _ensure_sqlite_parent_dir(url: str) -> None:
    if "sqlite" not in url:
        return
    if ":///" in url:
        path_part = url.split(":///", 1)[1]
    else:
        return
    path_part = path_part.split("?", 1)[0].split("#", 1)[0]
    if not path_part or path_part == ":memory:":
        return
    try:
        db_path = Path(path_part)
    except Exception:
        return
    if db_path.parent and str(db_path.parent) not in ("", "."):
        db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_async_engine():
    cfg = get_config()
    url = cfg.async_database_url or _derive_async_url(cfg.database_url)
    _ensure_sqlite_parent_dir(url)
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_async_engine(url, future=True, echo=False, connect_args=connect_args)


def get_async_session_factory():
    return async_sessionmaker(bind=get_async_engine(), expire_on_commit=False, class_=AsyncSession)


def reset_async_engine() -> None:
    get_async_engine.cache_clear()
