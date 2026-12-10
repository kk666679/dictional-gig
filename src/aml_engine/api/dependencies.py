"""API dependency helpers."""

from __future__ import annotations

from typing import Generator

from sqlalchemy.orm import Session

from aml_engine.database.connection import session_scope


def get_db() -> Generator[Session, None, None]:
    """Yield a database session for request-scoped use."""
    with session_scope() as session:
        yield session
