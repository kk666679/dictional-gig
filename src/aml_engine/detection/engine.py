"""Detection engine orchestration (canonical)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

import yaml

from aml_engine.core.config import get_config
from aml_engine.detection.canonical import DEFAULT_RULE_ORDER, evaluate_transaction as evaluate_transaction_canonical
from aml_engine.entities.transaction import Transaction


class DetectionEngine:
    """Run canonical AML rules against transactions.

    This engine is the single execution path for rule evaluation. It uses the
    canonical evaluator registry (AML-001..AML-011) and respects enable/disable
    config from configs/detection_rules.yaml. The `rules` argument is accepted
    for backward compatibility but ignored in favor of the canonical registry.
    """

    def __init__(self, rules: Iterable[Any] | None = None, rule_config: dict[str, Any] | None = None) -> None:
        self._legacy_rules = list(rules) if rules else []  # compatibility only
        self.rule_config = rule_config or self._load_rule_config()

    def _load_rule_config(self) -> dict[str, Any]:
        cfg = get_config()
        for candidate in (cfg.base_dir / "src" / "configs" / "detection_rules.yaml", cfg.base_dir / "configs" / "detection_rules.yaml"):
            path = candidate
            if path.exists():
                break
        else:
            path = cfg.base_dir / "configs" / "detection_rules.yaml"
        if not path.exists():
            return {}
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data.get("rules", data)

    def enabled_rules(self) -> set[str]:
        enabled: set[str] = set()
        for rule_id in DEFAULT_RULE_ORDER:
            spec = self.rule_config.get(rule_id)
            if isinstance(spec, dict):
                if spec.get("enabled", True):
                    enabled.add(rule_id)
            else:
                enabled.add(rule_id)
        return enabled

    def _enabled(self, rule_id: str) -> bool:
        spec = self.rule_config.get(rule_id)
        if isinstance(spec, dict):
            return bool(spec.get("enabled", True))
        return True

    def evaluate_transaction(self, transaction: Transaction, context: dict[str, Any]) -> list[dict[str, Any]]:
        return evaluate_transaction_canonical(
            transaction,
            companies=context.get("companies", {}),
            recent_counts=context.get("recent_counts", {}),
            mule_by_account=context.get("mule_by_account", {}),
            struct_by_account=context.get("struct_by_account", {}),
            layer_chains=context.get("layer_chains", []),
            enabled_rules=self.enabled_rules(),
        )

    def evaluate_all(self, transactions: Iterable[Transaction], context: dict[str, Any]) -> list[dict[str, Any]]:
        findings: list[dict[str, Any]] = []
        for transaction in transactions:
            findings.extend(self.evaluate_transaction(transaction, context))
        return findings
