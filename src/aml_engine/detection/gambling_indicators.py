"""AML-001: E-wallet to suspected gambling-linked company."""

from __future__ import annotations

from typing import Any

from aml_engine.detection.base_rule import BaseAMLRule, INSUFFICIENT_DATA, NO_FINDING, REVIEW_REQUIRED
from aml_engine.entities.transaction import Transaction


class GamblingIndicatorRule(BaseAMLRule):
    """Flag transfers to companies marked as suspected gambling-linked."""

    rule_id = "AML-001"

    def evaluate(self, transaction: Transaction, context: dict[str, Any]) -> dict[str, Any]:
        """Evaluate destination company gambling linkage."""
        companies = context.get("companies", {})
        destination = companies.get(transaction.destination_account)
        if destination is None:
            return self._result(
                status=INSUFFICIENT_DATA,
                transaction=transaction,
                entity_id=transaction.destination_account,
                evidence={"reason": "destination company not found"},
            )

        if destination.suspected_gambling_link:
            return self._result(
                status=REVIEW_REQUIRED,
                transaction=transaction,
                entity_id=destination.company_id,
                evidence={
                    "destination_company": destination.company_name,
                    "suspected_gambling_link": True,
                    "payment_channel": transaction.payment_channel,
                },
            )

        return self._result(
            status=NO_FINDING,
            transaction=transaction,
            entity_id=destination.company_id,
            evidence={"suspected_gambling_link": False},
        )
