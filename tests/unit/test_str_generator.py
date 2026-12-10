from aml_engine.reporting.str_generator import STRGenerator


def test_str_generator_writes_json_text_pdf(tmp_path):
    gen = STRGenerator(tmp_path)
    draft = gen.generate(
        case_id="CASE-1",
        entity_id="C-1",
        score=0.9,
        classification="HIGH",
        explanation={"rule_hits": [{"rule_id": "AML-001", "weight": 0.3, "evidence": {"k": "v"}}], "summary": "s", "disclaimer": "d"},
        transactions=[{"amount": 10}, {"amount": 5}],
        findings=[{"rule_id": "AML-001", "status": "REVIEW_REQUIRED"}],
    )
    assert (tmp_path / "CASE-1.json").exists()
    assert (tmp_path / "CASE-1.txt").exists()
    assert (tmp_path / "CASE-1.pdf").exists()
    assert draft.payload["transaction_summary"]["count"] == 2
