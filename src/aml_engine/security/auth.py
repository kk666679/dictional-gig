from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from aml_engine.core.config import get_config
from aml_engine.database.connection import session_scope
from aml_engine.security.models import UserModel

bearer = HTTPBearer(auto_error=False)


def _secret() -> str:
    return get_config().security.jwt_secret


def _alg() -> str:
    return get_config().security.jwt_algorithm


def _ttl_seconds() -> int:
    return int(get_config().app.jwt_ttl_seconds)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except Exception:
        return False


def create_token(username: str, roles: list[str]) -> str:
    ttl = _ttl_seconds()
    now = datetime.now(timezone.utc)
    payload = {"sub": username, "roles": roles, "iat": now, "exp": now + timedelta(seconds=ttl)}
    return jwt.encode(payload, _secret(), algorithm=_alg())


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, _secret(), algorithms=[_alg()])


def _extract_token(request: Request | None, creds: HTTPAuthorizationCredentials | None, token: str | None) -> str | None:
    if creds and creds.credentials:
        return creds.credentials
    if token:
        return token
    if request is not None:
        cookie = request.cookies.get("aml_access_token")
        if cookie:
            return cookie
        # NiceGUI/FastAPI websocket/header fallbacks not needed for standard API calls.
    return None


def get_current_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    token: str | None = Query(default=None),
) -> dict | None:
    raw = _extract_token(request, creds, token)
    if not raw:
        return None
    try:
        return decode_token(raw)
    except Exception:
        return None


def require_user(user: dict | None = Depends(get_current_user)) -> dict:
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="authentication required")
    return user


def require_role(*roles: str):
    def _check(user: dict = Depends(require_user)) -> dict:
        if not any(r in user.get("roles", []) for r in roles):
            raise HTTPException(status_code=403, detail=f"requires role: {roles}")
        return user
    return _check


def resolve_user_from_token(raw: str | None) -> dict | None:
    if not raw:
        return None
    try:
        return decode_token(raw)
    except Exception:
        return None
