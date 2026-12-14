from __future__ import annotations

from decimal import Decimal
from datetime import datetime, timezone

from aml_engine.core.config import get_config, reset_config
from aml_engine.database.connection import reset_engine, session_scope
from aml_engine.database.init import init_db
from aml_engine.database.models import CompanyModel, DetectionFindingModel, InvestigationCaseModel, RiskAssessmentModel, TransactionModel
from aml_engine.graph.factory import get_graph_repository
from aml_engine.graph.repository import extract_evidence_subgraph, extract_evidence_subgraph_stub
from aml_engine.graph.validation import validate_graph_config


def _configure(tmp_path, monkeypatch, name: str):
    db = tmp_path / name
    monkeypatch.setenv("AML_DATABASE_URL", f"sqlite:///{db}")
    monkeypatch.setenv("AML_GRAPH_ENABLED", "1")
    monkeypatch.setenv("AML_GRAPH_PROVIDER", "database")
    reset_config()
    reset_engine()


def _seed():
    init_db()
    with session_scope() as s:
        s.add(CompanyModel(company_id="ACC-1", company_name="Acme", business_type="retail", owner_id="OWN-1", suspected_gambling_link=False))
        s.add(InvestigationCaseModel(case_id="CASE-1", entity_id="ACC-1", status="OPEN"))
        s.add(TransactionModel(
            transaction_id="TX-1", source_account="ACC-1", destination_account="ACC-2",
            amount=Decimal("100.00"), currency="MYR", transaction_time=datetime.now(timezone.utc).replace(tzinfo=None),
            payment_channel="bank", transaction_reference="R1", merchant_id=None, transaction_purpose="invoice",
        ))
        s.add(DetectionFindingModel(rule_id="AML-001", transaction_id="TX-1", entity_id="ACC-1", status="REVIEW_REQUIRED", evidence={"reason": "test"}))
        s.add(RiskAssessmentModel(entity_id="ACC-1", score=Decimal("0.70"), classification="HIGH", explanation={"summary": "x"}))


def test_extract_evidence_subgraph_from_db(tmp_path, monkeypatch):
    _configure(tmp_path, monkeypatch, "graph.db")
    _seed()

    sg = extract_evidence_subgraph(case_id="CASE-1", entity_id="ACC-1", hops=2)
    ids = {n.id for n in sg.nodes}
    assert "ACC-1" in ids
    assert "ACC-2" in ids
    assert any(e.relationship == "TRANSFERRED_TO" for e in sg.edges)
    assert any(c.get("kind") == "transaction" for c in sg.citations)
    assert any(c.get("kind") == "case" and c.get("ref_id") == "CASE-1" for c in sg.citations)

    compat = extract_evidence_subgraph_stub(case_id="CASE-1", entity_id="ACC-1")
    assert any(n.id == "ACC-1" for n in compat.nodes)


def test_graph_factory_database_provider(tmp_path, monkeypatch):
    _configure(tmp_path, monkeypatch, "graph2.db")
    _seed()
    repo = get_graph_repository()
    assert repo is not None
    hood = repo.get_neighborhood("ACC-1", hops=1)
    assert hood.center_id == "ACC-1"
    assert any(n.id == "ACC-2" for n in hood.nodes)
    assert any(e.relationship == "TRANSFERRED_TO" for e in hood.edges)


def test_graph_validation_accepts_database_provider(monkeypatch):
    monkeypatch.setenv("AML_GRAPH_ENABLED", "1")
    monkeypatch.setenv("AML_GRAPH_PROVIDER", "database")
    reset_config()
    issues = validate_graph_config(get_config())
    assert issues == []
