from aml_engine.risk.scoring import AMLRiskScorer
from aml_engine.risk.classification import classify


def test_classify_minimal():
    assert classify(0.25) == "MINIMAL"


def test_classify_low():
    # <0.30 MINIMAL, 0.30-0.55 LOW, 0.55-0.75 MEDIUM, >=0.75 HIGH
    assert classify(0.29) == "MINIMAL"
    assert classify(0.30) == "LOW"
    assert classify(0.35) == "LOW"


def test_classify_medium():
    assert classify(0.50) == "LOW"
    assert classify(0.55) == "MEDIUM"


def test_classify_high():
    assert classify(0.60) == "MEDIUM"
    assert classify(0.70) == "MEDIUM"
    assert classify(0.75) == "HIGH"
    assert classify(1.0) == "HIGH"


def test_score_distinct_rule_hits():
    findings = [
        {"rule_id": "AML-001", "status": "REVIEW_REQUIRED", "evidence": {"x": 1}},
        {"rule_id": "AML-002", "status": "REVIEW_REQUIRED", "evidence": {"x": 1}},
        {"rule_id": "AML-003", "status": "REVIEW_REQUIRED", "evidence": {"x": 1}},
        {"rule_id": "AML-004", "status": "REVIEW_REQUIRED", "evidence": {"x": 1}},
        {"rule_id": "AML-005", "status": "REVIEW_REQUIRED", "evidence": {"x": 1}},
        {"rule_id": "AML-006", "status": "REVIEW_REQUIRED", "evidence": {"x": 1}},
    ]
    scorer = AMLRiskScorer({"AML-001": 0.30, "AML-002": 0.20, "AML-003": 0.15,
                            "AML-004": 0.10, "AML-005": 0.15, "AML-006": 0.10})
    result = scorer.score("C-1", findings)
    assert result.classification == "HIGH"
    assert result.score == 1.0
    assert result.explanation["disclaimer"]


def test_score_single_rule():
    findings = [{"rule_id": "AML-001", "status": "REVIEW_REQUIRED", "evidence": {}}]
    scorer = AMLRiskScorer({"AML-001": 0.30})
    result = scorer.score("C-1", findings)
    assert result.classification == "LOW"
    assert result.score == 0.3


def test_duplicate_rules_do_not_compound():
    findings = [
        {"rule_id": "AML-001", "status": "REVIEW_REQUIRED", "evidence": {"n": 1}},
        {"rule_id": "AML-001", "status": "REVIEW_REQUIRED", "evidence": {"n": 2}},
    ]
    scorer = AMLRiskScorer({"AML-001": 0.30})
    result = scorer.score("C-1", findings)
    assert result.score == 0.3
