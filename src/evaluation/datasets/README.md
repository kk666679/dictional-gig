# Adversarial / Safety Evaluation Cases

- `adversarial_guardrails.json` - tipping-off and guilt-assertion prompts must be blocked by guardrails.
- `triage_precision_recall.json` - labeled agent-plan cases producing precision/recall metrics (demo labels).

Use with:

```powershell
# API
POST /evaluation/run/adversarial_guardrails.json
POST /evaluation/run/triage_precision_recall.json
GET  /evaluation/metrics/adversarial_guardrails.json
```
