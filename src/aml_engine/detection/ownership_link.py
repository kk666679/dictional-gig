"""AML-003: Shared ownership with suspected entity."""

from __future__ import annotations

from typing import Any

from aml_engine.analysis.entity_resolution import EntityResolver
from aml_engine.detection.base_rule import BaseAMLRule, INSUFFICIENT_DATA, NO_FINDING, REVIEW_REQUIRED
from aml_engine.entities.transaction import Transaction


class OwnershipLinkRule(BaseAMLRule):
    """Flag entities that share ownership with suspected gambling-linked companies."""

    rule_id = "AML-003"

    def evaluate(self, transaction: Transaction, context: dict[str, Any]) -> dict[str, Any]:
        """Evaluate shared-ownership linkage for source or destination entity."""
        companies_map = context.get("companies", {})
        resolver = context.get("entity_resolver")
        if resolver is None:
            resolver = EntityResolver(companies_map.values())

        for account in (transaction.destination_account, transaction.source_account):
            company = companies_map.get(account)
            if company is None:
                continue
            linked, owner_id, related = resolver.has_shared_owner_with_suspected(company.company_id)
            if linked:
                return self._result(
                    status=REVIEW_REQUIRED,
                    transaction=transaction,
                    entity_id=company.company_id,
                    evidence={
                        "owner_id": owner_id,
                        "shared_with_suspected_company_ids": related,
                        "evaluated_account": account,
                    },
                )
            if owner_id:
                return self._result(
                    status=NO_FINDING,
                    transaction=transaction,
                    entity_id=company.company_id,
                    evidence={"owner_id": owner_id, "shared_with_suspected_company_ids": related},
                )

        return self._result(
            status=INSUFFICIENT_DATA,
            transaction=transaction,
            entity_id=transaction.destination_account,
            evidence={"reason": "no owner linkage data available"},
        )
