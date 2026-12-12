from __future__ import annotations

from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from aml_engine.core.config import get_config


@lru_cache(maxsize=1)
def get_engine():
    cfg = get_config()
    url = cfg.app.database_url
    connect_args = {}
    engine_kwargs = {}
    if url.startswith("sqlite"):
        connect_args = {"check_same_thread": False, "timeout": 30}
        engine_kwargs["pool_pre_ping"] = True
    return create_engine(url, future=True, echo=False, connect_args=connect_args, **engine_kwargs)


def reset_engine() -> None:
    get_engine.cache_clear()


def get_session_factory():
    return sessionmaker(bind=get_engine(), autoflush=False, autocommit=False, future=True)


@contextmanager
def session_scope() -> Session:
    SessionLocal = get_session_factory()
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
