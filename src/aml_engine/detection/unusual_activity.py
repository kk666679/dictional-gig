"""AML-005: Unusual transaction velocity."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from aml_engine.detection.base_rule import BaseAMLRule, INSUFFICIENT_DATA, NO_FINDING, REVIEW_REQUIRED
from aml_engine.entities.transaction import Transaction


class UnusualActivityRule(BaseAMLRule):
    """Flag accounts that exceed velocity thresholds in a rolling window."""

    rule_id = "AML-005"

    def evaluate(self, transaction: Transaction, context: dict[str, Any]) -> dict[str, Any]:
        """Evaluate count/amount velocity for the destination account."""
        history: list[Transaction] = context.get("transactions", [])
        config = context.get("config", {})
        window_hours = int(config.get("velocity_window_hours", 24))
        amount_threshold = float(config.get("velocity_amount_threshold", 5000))
        count_threshold = int(config.get("velocity_count_threshold", 10))

        if not history:
            return self._result(
                status=INSUFFICIENT_DATA,
                transaction=transaction,
                entity_id=transaction.destination_account,
                evidence={"reason": "no transaction history available"},
            )

        window_start = transaction.transaction_time - timedelta(hours=window_hours)
        window_txns = [
            item
            for item in history
            if item.destination_account == transaction.destination_account
            and window_start <= item.transaction_time <= transaction.transaction_time
        ]
        total_amount = float(sum((item.amount for item in window_txns), start=0))
        count = len(window_txns)
        triggered = count >= count_threshold or total_amount >= amount_threshold
        status = REVIEW_REQUIRED if triggered else NO_FINDING
        return self._result(
            status=status,
            transaction=transaction,
            entity_id=transaction.destination_account,
            evidence={
                "destination_account": transaction.destination_account,
                "window_hours": window_hours,
                "recent_count": count,
                "recent_total_amount": round(total_amount, 2),
                "count_threshold": count_threshold,
                "amount_threshold": amount_threshold,
            },
        )
