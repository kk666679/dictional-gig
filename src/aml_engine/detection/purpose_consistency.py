"""AML-004: Inconsistent payment description vs. business role."""

from __future__ import annotations

from typing import Any

from aml_engine.detection.base_rule import BaseAMLRule, INSUFFICIENT_DATA, NO_FINDING, REVIEW_REQUIRED
from aml_engine.entities.transaction import Transaction


class PurposeConsistencyRule(BaseAMLRule):
    """Flag purpose narratives that contradict the source entity role."""

    rule_id = "AML-004"

    _INCOMPATIBLE = {
        "groceries": {"salary", "refund"},
        "gaming": {"groceries", "salary", "medical"},
        "e-commerce": {"salary"},
    }

    def evaluate(self, transaction: Transaction, context: dict[str, Any]) -> dict[str, Any]:
        """Evaluate whether the purpose text is consistent with source role."""
        companies = context.get("companies", {})
        source = companies.get(transaction.source_account)
        purpose = (transaction.transaction_purpose or "").strip().lower()
        if source is None:
            return self._result(
                status=INSUFFICIENT_DATA,
                transaction=transaction,
                entity_id=transaction.source_account,
                evidence={"reason": "source company not found"},
            )
        if not purpose:
            return self._result(
                status=INSUFFICIENT_DATA,
                transaction=transaction,
                entity_id=source.company_id,
                evidence={"reason": "missing transaction_purpose"},
            )

        business = (source.business_type or "").strip().lower()
        blocked = self._INCOMPATIBLE.get(business, set())
        if purpose in blocked:
            return self._result(
                status=REVIEW_REQUIRED,
                transaction=transaction,
                entity_id=source.company_id,
                evidence={
                    "source_business_type": source.business_type,
                    "payment_purpose": transaction.transaction_purpose,
                    "reason": "purpose contradicts source entity role",
                },
            )

        return self._result(
            status=NO_FINDING,
            transaction=transaction,
            entity_id=source.company_id,
            evidence={
                "source_business_type": source.business_type,
                "payment_purpose": transaction.transaction_purpose,
            },
        )
