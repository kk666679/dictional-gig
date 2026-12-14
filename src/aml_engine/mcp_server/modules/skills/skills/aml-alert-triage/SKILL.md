# Skill: AML Alert Triage

## Purpose
Triage an AML alert from ingestion to severity assignment and disposition.

## Steps
1. **Fetch alert** using `aml.get_alert` with the alert id.
2. **Enrich entity** via `kg.run_cypher` to pull related accounts, counterparties, and jurisdictions.
3. **Screen** the entity name with `aml.screen_entity`.
4. **Score risk** with `ml.predict_fraud` on the transaction feature vector.
5. **Explain** the score with `ml.explain_prediction` (top 5 SHAP features).
6. **Classify severity**:
   - `critical` if sanctions match AND risk_score >= 0.9
   - `high` if risk_score >= 0.75
   - `medium` if risk_score >= 0.5
   - `low` otherwise
7. **Draft SAR** via `aml.draft_sar` for `critical`/`high` dispositions.

## Escalation
- Notify the compliance officer channel when `severity == "critical"`.
- Attach the Cypher path result (`kg.find_paths`) for the SAR narrative.