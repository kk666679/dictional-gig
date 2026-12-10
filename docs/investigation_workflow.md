# Investigation Workflow

## Principles
- Human-in-the-loop: analysts/compliance officers make final determinations.
- Every action is auditable (`audit_logs`).
- Findings are review signals, not legal verdicts.

## Workflow
1. **Detect**: rules emit findings; risk scoring classifies entities.
2. **Triage**: analyst acknowledges/dismisses/escalates alerts (`/alerts/{id}/triage`).
3. **Case**: escalations create/open cases; notes and decisions are recorded.
4. **EDD**: request/approve/execute restrictions or blocks (four-eyes approval enforced).
5. **STR draft**: system generates JSON/text/PDF draft; officer edits rationale/actions.
6. **File/Track**: STR filing status tracked (draft/filed/acknowledged/outcome).
7. **Export**: audit/case exports available for review packages.

## Roles
- `analyst`: view/triage, add evidence, support cases.
- `compliance_officer`: approve EDD, close cases, STR decisions/edits.
- `admin`: full access including protected admin actions.

## Evidence
Evidence uploads are chunked and indexed for semantic search (`/evidence/{case_id}/search`). Uploads can be stored in S3 when enabled.

## Auditability
Case creation/notes/closure, STR edits, EDD actions, and pipeline actions are written to `audit_logs`. Use `/exports/audit` for JSONL export.
