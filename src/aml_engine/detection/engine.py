"""Detection engine orchestration."""

from __future__ import annotations

from typing import Any, Iterable

from aml_engine.detection.base_rule import BaseAMLRule
from aml_engine.entities.transaction import Transaction


class DetectionEngine:
    """Run a set of AML rules against transactions."""

    def __init__(self, rules: Iterable[BaseAMLRule]) -> None:
        self.rules = list(rules)

    def evaluate_transaction(self, transaction: Transaction, context: dict[str, Any]) -> list[dict[str, Any]]:
        """Evaluate one transaction against all rules.

        Args:
            transaction: Transaction to evaluate.
            context: Shared evaluation context.

        Returns:
            List of rule findings.
        """
        return [rule.evaluate(transaction, context) for rule in self.rules]

    def evaluate_all(self, transactions: Iterable[Transaction], context: dict[str, Any]) -> list[dict[str, Any]]:
        """Evaluate many transactions.

        Args:
            transactions: Transactions to evaluate.
            context: Shared evaluation context.

        Returns:
            Flat list of findings.
        """
        findings: list[dict[str, Any]] = []
        for transaction in transactions:
            findings.extend(self.evaluate_transaction(transaction, context))
        return findings
