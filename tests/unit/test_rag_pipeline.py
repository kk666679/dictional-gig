from __future__ import annotations

from aml_engine.database.init import init_db
from aml_engine.rag.pipeline import RAGPipeline


def test_rag_pipeline_ingest_and_answer(tmp_path, monkeypatch):
    db = tmp_path / "rag.db"
    monkeypatch.setenv("AML_DATABASE_URL", f"sqlite:///{db}")
    from aml_engine.core.config import get_config
    from aml_engine.database.connection import reset_engine
    get_config.cache_clear(); reset_engine()
    init_db()

    rag = RAGPipeline(redact_pii=False)
    res = rag.ingest_text(case_id="CASE-1", source_name="statement.txt", text="Customer transferred RM 9000 to a mule account. The transfer was rapid and repeated.")
    assert res["chunks_indexed"] >= 1

    ans = rag.answer(case_id="CASE-1", question="Why was the transfer suspicious?", k=2)
    assert ans.citations
    assert "mule" in ans.answer.lower() or "transfer" in ans.answer.lower()
    assert "not a legal determination" in ans.disclaimer.lower()
