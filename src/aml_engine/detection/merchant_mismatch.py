"""AML-002: Merchant business purpose mismatch."""

from __future__ import annotations

from typing import Any

from aml_engine.detection.base_rule import BaseAMLRule, INSUFFICIENT_DATA, NO_FINDING, REVIEW_REQUIRED
from aml_engine.entities.transaction import Transaction


class MerchantMismatchRule(BaseAMLRule):
    """Flag payment purpose that contradicts declared business type."""

    rule_id = "AML-002"

    def evaluate(self, transaction: Transaction, context: dict[str, Any]) -> dict[str, Any]:
        """Evaluate purpose-to-business consistency for destination merchant."""
        companies = context.get("companies", {})
        config = context.get("config", {})
        purpose_map = config.get("purpose_business_map", {})
        destination = companies.get(transaction.destination_account)

        if destination is None:
            return self._result(
                status=INSUFFICIENT_DATA,
                transaction=transaction,
                entity_id=transaction.destination_account,
                evidence={"reason": "destination company not found"},
            )

        purpose = (transaction.transaction_purpose or "").strip().lower()
        business = (destination.business_type or "").strip().lower()
        if not purpose or not business:
            return self._result(
                status=INSUFFICIENT_DATA,
                transaction=transaction,
                entity_id=destination.company_id,
                evidence={
                    "declared_business": destination.business_type,
                    "payment_purpose": transaction.transaction_purpose,
                    "reason": "missing purpose or business type",
                },
            )

        allowed = [str(item).lower() for item in purpose_map.get(purpose, [])]
        if allowed and business not in allowed:
            return self._result(
                status=REVIEW_REQUIRED,
                transaction=transaction,
                entity_id=destination.company_id,
                evidence={
                    "declared_business": destination.business_type,
                    "payment_purpose": transaction.transaction_purpose,
                    "allowed_business_for_purpose": allowed,
                },
            )

        return self._result(
            status=NO_FINDING,
            transaction=transaction,
            entity_id=destination.company_id,
            evidence={
                "declared_business": destination.business_type,
                "payment_purpose": transaction.transaction_purpose,
                "allowed_business_for_purpose": allowed,
            },
        )
