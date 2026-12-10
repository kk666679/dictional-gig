"""AML-006: Incomplete supporting documentation."""

from __future__ import annotations

from typing import Any

from aml_engine.detection.base_rule import BaseAMLRule, NO_FINDING, REVIEW_REQUIRED
from aml_engine.entities.transaction import Transaction


class DocumentationCompletenessRule(BaseAMLRule):
    """Flag transactions missing required documentation fields."""

    rule_id = "AML-006"

    def evaluate(self, transaction: Transaction, context: dict[str, Any]) -> dict[str, Any]:
        """Evaluate required documentation fields."""
        config = context.get("config", {})
        required = list(config.get("required_documentation", ["transaction_reference", "transaction_purpose"]))
        missing: list[str] = []
        for field in required:
            value = getattr(transaction, field, None)
            if value is None or (isinstance(value, str) and not value.strip()):
                missing.append(field)

        status = REVIEW_REQUIRED if missing else NO_FINDING
        return self._result(
            status=status,
            transaction=transaction,
            entity_id=transaction.destination_account,
            evidence={"missing_fields": missing, "required_fields": required},
        )
