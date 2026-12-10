from __future__ import annotations

import os
import pytest


@pytest.fixture(autouse=True)
def _isolate_db(tmp_path, monkeypatch):
    db = tmp_path / "test.db"
    monkeypatch.setenv("AML_DATABASE_URL", f"sqlite:///{db}")
    monkeypatch.setenv("AML_ENV", "test")
    monkeypatch.setenv("AML_JWT_SECRET", "test-secret-123456789012345678901234567890")
    try:
        from aml_engine.core.config import get_config
        get_config.cache_clear()
    except Exception:
        pass
    try:
        from aml_engine.database.connection import reset_engine
        reset_engine()
    except Exception:
        pass
    yield
    try:
        from aml_engine.core.config import get_config
        get_config.cache_clear()
    except Exception:
        pass
    try:
        from aml_engine.database.connection import reset_engine
        reset_engine()
    except Exception:
        pass
