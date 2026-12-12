import pytest
try:
    import sqlalchemy  # noqa: F401
except Exception:
    pytest.skip("sqlalchemy not usable in this environment", allow_module_level=True)
pytest.importorskip("fastapi")


def test_assistant_and_audit_endpoints(tmp_path, monkeypatch):
    db = tmp_path / "assistant.db"
    monkeypatch.setenv("AML_DATABASE_URL", f"sqlite:///{db}")
    from aml_engine.core.config import get_config
    from aml_engine.database.connection import reset_engine
    get_config.cache_clear(); reset_engine()

    from scripts import seed, run_pipeline
    seed.main(); run_pipeline.main(seed_if_empty=False)

    from fastapi.testclient import TestClient
    from aml_engine.api.main import app
    with TestClient(app) as c:
        assert c.post("/auth/bootstrap", json={"username": "admin", "password": "admin123"}).status_code == 200
        login = c.post("/auth/login", json={"username": "admin", "password": "admin123"})
        assert login.status_code == 200
        token = login.json()["access_token"]
        h = {"Authorization": f"Bearer {token}"}

        ctx = c.get("/api/assistant/context", headers=h)
        assert ctx.status_code == 200
        body = ctx.json()
        assert "snapshot" in body
        assert body["snapshot"]["transactions_total"] > 0
        assert "disclaimer" in body

        ask = c.post("/api/assistant/ask", headers=h, json={"question": "What are the highest-risk AML alerts and open cases?", "use_rag": False, "use_agents": False})
        assert ask.status_code == 200
        ans = ask.json()
        assert ans["question"]
        assert isinstance(ans["answer"], str) and len(ans["answer"]) > 10
        assert "disclaimer" in ans
        assert "snapshot" in ans

        audit = c.get("/api/audit?limit=10", headers=h)
        assert audit.status_code == 200
        rows = audit.json()
        assert isinstance(rows, list)
