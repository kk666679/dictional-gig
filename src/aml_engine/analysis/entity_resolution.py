"""Entity resolution helpers."""

from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from aml_engine.entities.company import Company


class EntityResolver:
    """Resolve ownership and identity links between companies."""

    def __init__(self, companies: Iterable[Company]) -> None:
        self._companies = {company.company_id: company for company in companies}
        self._by_owner: dict[str, list[str]] = defaultdict(list)
        for company in self._companies.values():
            if company.owner_id:
                self._by_owner[company.owner_id].append(company.company_id)

    def find_shared_ownership(self, company_id: str) -> list[str]:
        """Find companies sharing the same owner as the given company.

        Args:
            company_id: Company identifier.

        Returns:
            Related company IDs with the same owner, excluding the input company.
        """
        company = self._companies.get(company_id)
        if company is None or not company.owner_id:
            return []
        return [cid for cid in self._by_owner.get(company.owner_id, []) if cid != company_id]

    def has_shared_owner_with_suspected(self, company_id: str) -> tuple[bool, str | None, list[str]]:
        """Check whether a company shares ownership with a suspected entity.

        Args:
            company_id: Company identifier.

        Returns:
            Tuple of (is_linked, owner_id, linked_company_ids).
        """
        company = self._companies.get(company_id)
        if company is None or not company.owner_id:
            return False, None, []
        related = self._by_owner.get(company.owner_id, [])
        suspected_related = [
            cid
            for cid in related
            if cid != company_id and bool(self._companies[cid].suspected_gambling_link)
        ]
        return len(suspected_related) > 0, company.owner_id, suspected_related

    def get(self, company_id: str) -> Company | None:
        """Return a company by id."""
        return self._companies.get(company_id)
