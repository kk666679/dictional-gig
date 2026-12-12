from __future__ import annotations

import pytest

pytest.importorskip("fastapi")


def _bootstrap(c):
    r = c.post("/auth/bootstrap", json={"username": "admin", "password": "admin12345"})
    assert r.status_code == 200
    login = c.post("/auth/login", json={"username": "admin", "password": "admin12345"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_rag_and_agents_endpoints(tmp_path, monkeypatch):
    db = tmp_path / "api_rag.db"
    monkeypatch.setenv("AML_DATABASE_URL", f"sqlite:///{db}")
    from aml_engine.core.config import get_config
    from aml_engine.database.connection import reset_engine
    get_config.cache_clear(); reset_engine()
    from aml_engine.database.init import init_db
    init_db()

    # seed evidence directly
    from aml_engine.rag.pipeline import RAGPipeline
    rag = RAGPipeline(redact_pii=False)
    rag.ingest_text(case_id="CASE-API-1", source_name="evidence.txt", text="Subject transferred funds to a suspected gambling merchant and then onward to an e-commerce account.")

    from fastapi.testclient import TestClient
    from aml_engine.api.main import app
    with TestClient(app) as c:
        h = _bootstrap(c)

        s = c.get("/rag/status", headers=h)
        assert s.status_code == 200
        assert s.json()["enabled"] is True

        q = c.post("/rag/query", headers=h, json={"case_id": "CASE-API-1", "question": "What happened to the funds?", "k": 3})
        assert q.status_code == 200
        body = q.json()
        assert body["citations"]
        assert "disclaimer" in body

        agents = c.get("/agents", headers=h)
        assert agents.status_code == 200
        names = {a["name"] for a in agents.json()["agents"]}
        assert "rag_agent" in names

        run = c.post("/agents/run", headers=h, json={"goal": "answer case question", "case_id": "CASE-API-1", "question": "Summarize the evidence", "context": {"k": 2}})
        assert run.status_code == 200
        out = run.json()
        assert out["plan"]
        assert out["results"]
        assert out["disclaimer"]

        # Per-agent RBAC metadata exposed
        report_meta = [a for a in agents.json()["agents"] if a["name"] == "report_agent"][0]
        assert "analyst" not in report_meta["allowed_roles"]
        assert "compliance_officer" in report_meta["allowed_roles"]

        # Enforce per-agent scope: analyst role cannot run report_agent
        from aml_engine.database.connection import session_scope
        from aml_engine.security.auth import create_token, hash_password
        from aml_engine.security.models import UserModel
        with session_scope() as s:
            s.add(UserModel(username="analyst1", password_hash=hash_password("analyst12345"), roles="analyst", display_name="analyst1"))
        analyst_token = create_token("analyst1", ["analyst"])
        ah = {"Authorization": f"Bearer {analyst_token}"}
        denied = c.post("/agents/run/report_agent", headers=ah, json={"goal": "draft str", "entity_id": "C-GAMB-001"})
        assert denied.status_code == 403
        # but analyst can run triage agent
        allowed = c.post("/agents/run/triage_agent", headers=ah, json={"goal": "triage entity risk", "entity_id": "C-GAMB-001"})
        assert allowed.status_code == 200
