# Architecture

## Overview
The system is a modular monolith organized by AML domain layers. All final risk decisions are human-reviewed; the engine produces review findings and explainable risk signals. See also **`docs/blueprint/README.md`** for the target agentic AML + knowledge graph + multi-agent evolution (Layer 0–2 and agent/skill/eval/harness).

## Layers
- **Ingestion** (`aml_engine.ingestion`): e-wallet/e-commerce loaders, document extraction.
- **Validation** (`aml_engine.validation`): Pydantic schema validation and domain object construction.
- **Analysis** (`aml_engine.analysis`): NetworkX fund-flow graph helpers, entity resolution, mule/structuring/layering scans (operational heuristics). A **persistent knowledge graph** substrate is introduced under `aml_engine.graph` (blueprint Layer 0) with adapters/evidence extraction stubs; production ER and graph stores are integrated incrementally.
- **Detection** (`aml_engine.detection`): rule engine + AML-001..AML-011 rule modules. Rules are config-driven via `configs/detection_rules.yaml`.
- **Risk** (`aml_engine.risk`): weighted additive scoring, combination bonuses, explainable output.
- **Investigation** (`aml_engine.investigation`): case lifecycle with audit logging.
- **Reporting** (`aml_engine.reporting`): STR draft generation (JSON/text/PDF).
- **API** (`aml_engine.api`): FastAPI endpoints, dashboard, SSE.
- **Persistence** (`aml_engine.database`): SQLAlchemy models/repositories, SQLite/Postgres.
- **Retrieval** (`aml_engine.retrieval`): deterministic/local embedding + vector search over evidence chunks (complements graph evidence subgraphs).
- **Workers** (`aml_engine.workers`): Celery tasks with sync fallback.
- **MCP** (`aml_engine.mcp_server`): read-only FastMCP adapter over agentic primitives. Exposes audited tools/resources/prompts for alerts, cases, evidence search, graph status/subgraph, config, and action logs. No mutation tools (case/report writes remain authenticated API endpoints). Capability absence is enforced via per-agent tool scopes (`mcp_server.toolsets`) and role-aware primitive enforcement (`agentic.policy`/`enforcement`).
- **Notifications** (`aml_engine.notifications`): webhook/Slack/Teams alerts.
- **Orchestration (scaffold)** (`aml_engine.orchestration`): role cards and plan contracts for supervisor-mediated multi-agent flows (implementation via LangGraph/A2A to be integrated).

## Data flow
Sources → ingestion/validation → graph/entity analysis → rules → risk scoring → case/STR/reporting → dashboard/API/MCP (and future agent/orchestration consumers).

## Security and audit
- JWT auth with role checks.
- Audit log records case mutations and STR actions.
- Metrics endpoint can be restricted by env allowlist in production.
- Tenant context header (`X-Org-Id`) is accepted as a multi-tenancy hook (single-tenant default).
- **Blueprint alignment:** treat external/customer content as untrusted in agent flows; prefer **action-log-based** audit for agent/tool traces; least-privilege tool scopes per role when agentic mode is enabled.

## Deployment
Docker Compose provides db (pgvector), redis, api, worker, mcp. Production should use managed Postgres, TLS termination, secret manager, and network-restricted metrics. Knowledge graph and orchestration backends are optional and configured via `configs/settings.yaml` / environment (see `AML_GRAPH_*`, `AML_AGENTIC_*`).
