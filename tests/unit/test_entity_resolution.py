"""Unit tests for entity resolution."""

from aml_engine.analysis.entity_resolution import EntityResolver
from aml_engine.entities.company import Company


def test_find_shared_ownership() -> None:
    companies = [
        Company(
            company_id="C-GAMB-001",
            company_name="Gambling Co",
            business_type="gaming",
            owner_id="OWNER-9",
            suspected_gambling_link=True,
        ),
        Company(
            company_id="C-ECOM-002",
            company_name="Ecom Co",
            business_type="groceries",
            owner_id="OWNER-9",
            suspected_gambling_link=False,
        ),
    ]
    resolver = EntityResolver(companies)
    result = resolver.find_shared_ownership("C-GAMB-001")
    assert result == ["C-ECOM-002"]


def test_no_shared_ownership() -> None:
    companies = [
        Company(
            company_id="C1",
            company_name="Solo Co",
            business_type="retail",
            owner_id="OWNER-A",
            suspected_gambling_link=False,
        ),
    ]
    resolver = EntityResolver(companies)
    result = resolver.find_shared_ownership("C1")
    assert result == []
