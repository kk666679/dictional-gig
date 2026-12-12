"""API dependency helpers."""

from __future__ import annotations

from typing import Generator

from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session

from aml_engine.core.config import get_config
from aml_engine.database.connection import session_scope
from aml_engine.security.auth import get_current_user


def get_db() -> Generator[Session, None, None]:
    """Yield a database session for request-scoped use."""
    with session_scope() as session:
        yield session


def get_optional_user(request: Request) -> dict | None:
    auth = request.headers.get("authorization")
    token = None
    if auth and auth.lower().startswith("bearer "):
        token = auth.split(" ", 1)[1].strip()
    if not token:
        token = request.query_params.get("token")
    if not token:
        return None
    try:
        from aml_engine.security.auth import decode_token
        return decode_token(token)
    except Exception:
        return None


def require_roles(*roles: str):
    def dep(request: Request) -> dict:
        auth = request.headers.get("authorization")
        # allow bearer from header only here
        token = None
        if auth and auth.lower().startswith("bearer "):
            token = auth.split(" ", 1)[1].strip()
        user = None
        if token:
            from aml_engine.security.auth import decode_token
            try:
                user = decode_token(token)
            except Exception:
                user = None
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="authentication required")
        if roles and not any(r in user.get("roles", []) for r in roles):
            raise HTTPException(status_code=403, detail=f"requires role: {roles}")
        return user
    return dep


def tenant_scope(request: Request | None = None, entity_id: str | None = None) -> str | None:
    """Lightweight multi-tenancy hook. Single-tenant default; request header overrides config."""
    if request is not None:
        org = getattr(request.state, "org_id", None)
        if org:
            return str(org)
    return get_config().app.default_org
