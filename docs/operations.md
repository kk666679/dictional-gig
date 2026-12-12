# Operations

## Production checklist
- Set strong `AML_JWT_SECRET` (>=32 chars) and rotate via secret manager.
- Set `AML_ENV=production`; enable TLS at reverse proxy/load balancer.
- Use managed Postgres + backups/PITR; keep audit logs append-only.
- Restrict `/metrics` to internal networks (`AML_METRICS_ALLOWLIST`, default internal-only in prod).
- Run workers separately from API; monitor queue depth and failures.
- Configure S3/object lock for evidence where required.
- If enabling blueprint features, review `AML_GRAPH_*`, `AML_AGENTIC_*`, and keep agent/tool scopes least-privilege; treat agent action traces as auditable records (see `docs/blueprint/README.md`).

## Blueprint feature flags (graph / agentic)

- **Graph (Layer 0):** `AML_GRAPH_ENABLED`, `AML_GRAPH_PROVIDER` (`memory` default), `AML_GRAPH_URI`/DB/creds for future adapters, `AML_GRAPH_EVIDENCE_MAX_*`. `validate_runtime_security` enforces graph rules when enabled (including stricter checks in production/strict modes). Inspect runtime state via `GET /graph/status` (roles: `analyst`, `compliance_officer`, `admin`) and via `GET /api/intelligence/config/status`.
- **Agentic (Layer 1/2):** `AML_AGENTIC_PRIMITIVES_ENABLED`, `AML_AGENTIC_ORCHESTRATION_ENABLED`, `AML_AGENTIC_REQUIRE_ACTION_LOG` (default true in config), `AML_AGENTIC_MAX_TOOL_STEPS`. MCP read tools currently call audited primitives in `aml_engine.agentic.services`; enforcement scaffold lives in `aml_engine.agentic.enforcement` / `policy` (tighten roles before broad autonomous use).
- **Action logs:** table `agent_action_logs` (model `AgentActionLogModel`, Alembic `0005_agent_actions.py`). Helper `aml_engine.observability.agent_actions.log_agent_action` writes bounded summaries and evidence refs. **Advisory vs strict:** when `require_action_log` is true, the helper treats persistence failures as warnings by default unless a caller passes `strict=True` (fail closed) — prefer strict only on paths you explicitly designate as must-audit.

## Migrations / schema (agent action log)

- Run `alembic upgrade head` after pulling changes that include `0005_agent_actions.py`. On SQLite dev, batch mode is used where applicable by Alembic env; on Postgres use standard upgrades. Verify table exists before relying on audited MCP/primitive paths.

## Multi-tenancy / RBAC / RLS
- RBAC: endpoint role guards (`analyst`, `compliance_officer`, `admin`).
- Multi-tenancy hook: API accepts `X-Org-Id` and returns it; default single-tenant.
- PostgreSQL RLS: recommended for production multi-tenant deployments; see migration/DBA notes (enable RLS policies per org_id column when multi-tenant schema is activated).

## Backups and DR
- Daily DB snapshots + PITR; verify restore quarterly.
- Retain `audit_logs` and STR artifacts per policy (>=7 years where applicable).
- Store evidence in versioned object storage; export audit JSONL for immutable archive.

## Project AI Gateway (optional LLM provider)

The LLM gateway supports `provider=project_ai_gateway` (OpenAI-compatible Chat Completions). Base URL resolves from `AML_LLM_API_BASE` / `PROJECT_AI_GATEWAY_BASE_URL` / `AI_GATEWAY_BASE_URL` (default `https://ai-gateway.vercel.sh/v1` when unset).

Set only when you explicitly enable LLM calls:
- `AML_LLM_ENABLED=1`
- `AML_LLM_PROVIDER=project_ai_gateway`
- `AML_LLM_MODEL=<provider/model>` (example: `openai/gpt-4o-mini` or a gateway-supported model id)
- `PROJECT_AI_GATEWAY_API_KEY=<key>` (or set `AML_LLM_API_KEY_ENV` to your key env var name)
- Optional: `PROJECT_AI_GATEWAY_BASE_URL`, `AML_LLM_API_BASE`, `AML_LLM_API_KEY_ENV`, `AML_LLM_GATEWAY_USER`, `AML_LLM_GATEWAY_TAGS`

Legacy `AI_GATEWAY_*` env names are accepted as fallbacks for compatibility.

Safety defaults remain: PII redaction before egress (`AML_LLM_REDACT_PII=1`), optional block-on-PII, provider allowlist, and audit logging of redacted request metadata. Keep disabled for fully offline/local operation.

## SOC 2 evidence pointers
- Access control: JWT/RBAC, audit logs, change history.
- Monitoring: Prometheus metrics, structured logs, alerting.
- Change management: git history, tests, review checklist.
- Data protection: TLS, secret management, backups, least privilege.


