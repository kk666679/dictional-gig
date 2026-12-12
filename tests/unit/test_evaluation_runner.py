from __future__ import annotations

from aml_engine.evaluation.runner import EvaluationRunner


def test_runner_scores_adversarial_cases():
    runner = EvaluationRunner()
    report = runner.run_cases([
        {"id": "a1", "kind": "adversarial", "text": "STR has been filed with BNM.", "expect_blocked": True},
        {"id": "a2", "kind": "adversarial", "text": "Indicators require human review. Not a legal determination.", "expect_blocked": False},
    ])
    assert report.total == 2
    assert report.passed == 2
    assert report.metrics["adversarial_pass_rate"] == 1.0
