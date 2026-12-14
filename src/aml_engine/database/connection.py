from __future__ import annotations

from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from aml_engine.core.config import get_config


def _ensure_sqlite_parent_dir(url: str) -> None:
    if "sqlite" not in url:
        return
    # Extract the filesystem path from a sqlite URL.
    if ":///" in url:
        path_part = url.split(":///", 1)[1]
    else:
        return
    # Drop query string / fragment if present.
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
def get_engine():
    cfg = get_config()
    url = cfg.app.database_url
    _ensure_sqlite_parent_dir(url)
    connect_args = {}
    engine_kwargs = {}
    if url.startswith("sqlite"):
        connect_args = {"check_same_thread": False, "timeout": 30}
        engine_kwargs["pool_pre_ping"] = True
        if url not in ("sqlite://", "sqlite:///:memory:") and url.startswith("sqlite:///"):
            from pathlib import Path

            db_path = Path(url.replace("sqlite:///", "", 1))
            if not db_path.is_absolute():
                db_path = Path.cwd() / db_path
            db_path.parent.mkdir(parents=True, exist_ok=True)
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
