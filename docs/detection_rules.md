# Detection Rules

All rules return `REVIEW_REQUIRED`, `NO_FINDING`, or `INSUFFICIENT_DATA`. Rules never emit guilt verdicts.

| Rule | Description | Main signal | Default weight |
|---|---|---|---:|
| AML-001 | E-wallet to suspected gambling-linked company | destination suspected gambling link | 0.30 |
| AML-002 | Merchant business purpose mismatch | purpose vs declared business | 0.20 |
| AML-003 | Shared ownership with suspected entity | owner linkage | 0.15 |
| AML-004 | Inconsistent payment description | source role vs purpose | 0.10 |
| AML-005 | Unusual transaction velocity | count/amount burst in window | 0.15 |
| AML-006 | Incomplete supporting documentation | missing required fields | 0.10 |
| AML-007 | Mule account behavior | fan-in/out, hold time, velocity | 0.20 |
| AML-008 | Structuring / threshold avoidance | sub-threshold clusters | 0.15 |
| AML-009 | Shell/front disguise | mismatch + registry/behavior signals | 0.15 |
| AML-010 | Layering chain | rapid multi-hop preserved amount | 0.20 |
| AML-011 | Unregulated intermediary | aggregator/opaque settlement pattern | 0.10 |

## Configuration
- Enable/disable and metadata: `configs/detection_rules.yaml` (hot-read by `DetectionEngine`).
- Weights/thresholds: `configs/risk_weights.yaml`.
- Runtime thresholds: `configs/settings.yaml`.

## Adding a rule
1. Implement `BaseAMLRule` in `src/aml_engine/detection/`.
2. Register it in the pipeline/rule wiring.
3. Add config in `detection_rules.yaml` and weight in `risk_weights.yaml`.
4. Add unit tests and update this document.
