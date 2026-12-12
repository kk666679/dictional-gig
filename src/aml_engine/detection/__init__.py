"""Unified detection registry (canonical contract).

This module exposes the canonical rule evaluation path used by the pipeline and
DetectionEngine. Rule semantics are implemented in `aml_engine.detection.canonical`
to preserve existing pipeline behavior while providing a single registry/contract.
"""

from .canonical import DEFAULT_RULE_ORDER, RULE_EVALUATORS, evaluate_transaction

__all__ = ["DEFAULT_RULE_ORDER", "RULE_EVALUATORS", "evaluate_transaction"]
