"""Base detection rule interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from aml_engine.entities.transaction import Transaction

REVIEW_REQUIRED = "REVIEW_REQUIRED"
NO_FINDING = "NO_FINDING"
INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class BaseAMLRule(ABC):
    """Base class for AML detection rules."""

    rule_id: str = "AML-BASE"

    @abstractmethod
    def evaluate(self, transaction: Transaction, context: dict[str, Any]) -> dict[str, Any]:
        """Evaluate a transaction and return a finding.

        Args:
            transaction: Transaction under evaluation.
            context: Evaluation context (companies, graph, history, config).

        Returns:
            Finding dictionary containing rule_id, status, transaction_id, entity_id, evidence.
        """
        raise NotImplementedError

    def _result(
        self,
        *,
        status: str,
        transaction: Transaction,
        entity_id: str | None,
        evidence: dict[str, Any],
    ) -> dict[str, Any]:
        """Build a normalized rule result."""
        return {
            "rule_id": self.rule_id,
            "status": status,
            "transaction_id": transaction.transaction_id,
            "entity_id": entity_id,
            "evidence": evidence,
        }
