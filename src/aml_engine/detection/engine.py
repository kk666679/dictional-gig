"""Detection engine orchestration."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

import yaml

from aml_engine.core.config import get_config
from aml_engine.detection.base_rule import BaseAMLRule
from aml_engine.entities.transaction import Transaction


class DetectionEngine:
    """Run a set of AML rules against transactions."""

    def __init__(self, rules: Iterable[BaseAMLRule], rule_config: dict[str, Any] | None = None) -> None:
        self.rules = list(rules)
        self.rule_config = rule_config or self._load_rule_config()

    def _load_rule_config(self) -> dict[str, Any]:
        cfg = get_config()
        path = cfg.base_dir / "configs" / "detection_rules.yaml"
        if not path.exists():
            return {}
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data.get("rules", data)

    def _enabled(self, rule_id: str) -> bool:
        spec = self.rule_config.get(rule_id)
        if isinstance(spec, dict):
            return bool(spec.get("enabled", True))
        return True

    def evaluate_transaction(self, transaction: Transaction, context: dict[str, Any]) -> list[dict[str, Any]]:
        return [rule.evaluate(transaction, context) for rule in self.rules if self._enabled(rule.rule_id)]

    def evaluate_all(self, transactions: Iterable[Transaction], context: dict[str, Any]) -> list[dict[str, Any]]:
        findings: list[dict[str, Any]] = []
        for transaction in transactions:
            findings.extend(self.evaluate_transaction(transaction, context))
        return findings
