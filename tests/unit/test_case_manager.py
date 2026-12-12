import pytest

try:
    import sqlalchemy  # noqa: F401
except Exception:
    pytest.skip("sqlalchemy not usable in this environment", allow_module_level=True)

from aml_engine.database.init import init_db
from aml_engine.investigation.case_manager import CaseManager


def test_case_manager_lifecycle():
    init_db()
    cm = CaseManager()
    c = cm.create("CASE-1", "C-1", actor="tester", notes="opened")
    assert c.status == "OPEN"
    c2 = cm.add_notes("CASE-1", "reviewed docs", actor="analyst")
    assert "reviewed docs" in c2.notes
    c3 = cm.close("CASE-1", actor="officer", decision="ESCALATE", reason="risk")
    assert c3.status == "CLOSED"
    got = cm.get("CASE-1")
    assert got is not None
    assert got.case_id == "CASE-1"
