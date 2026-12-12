"""Unit tests for authentication."""

import pytest

bcrypt = pytest.importorskip("bcrypt")
jwtmod = pytest.importorskip("jwt")
try:
    import sqlalchemy  # noqa: F401
except Exception:
    pytest.skip("sqlalchemy not usable in this environment", allow_module_level=True)

from aml_engine.security.auth import create_token, decode_token, hash_password, require_role, require_user, verify_password


def test_hash_password() -> None:
    password = "secret"
    hashed = hash_password(password)
    assert bcrypt.checkpw(password.encode(), hashed.encode())
    assert verify_password(password, hashed)


def test_create_and_decode_token(monkeypatch) -> None:
    monkeypatch.setenv("AML_JWT_SECRET", "test-secret-123456789012345678901234567890")
    username = "admin"
    roles = ["admin", "compliance_officer", "analyst"]
    token = create_token(username, roles)
    decoded = decode_token(token)
    assert decoded["sub"] == username
    assert decoded["roles"] == roles


def test_require_user() -> None:
    user = {"sub": "admin", "roles": ["admin"]}
    result = require_user(user)
    assert result == user


def test_require_role() -> None:
    checker = require_role("admin")
    user = {"sub": "admin", "roles": ["admin"]}
    assert checker(user) == user
