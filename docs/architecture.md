# Architecture

## Overview
The system is a modular monolith organized by AML domain layers. All final risk decisions are human-reviewed; the engine produces review findings and explainable risk signals.

## Layers
- Ingestion (`aml_engine.ingestion`): e-wallet/e-commerce loaders, document extraction.
- Validation (`aml_engine.validation`): Pydantic schema validation and domain object construction.
- Analysis (`aml_engine.analysis`): NetworkX fund-flow graph, entity resolution, mule/structuring/layering scans.
- Detection (`aml_engine.detection`): rule engine + AML-001..AML-011 rule modules. Rules are config-driven via `configs/detection_rules.yaml`.
- Risk (`aml_engine.risk`): weighted additive scoring, combination bonuses, explainable output.
- Investigation (`aml_engine.investigation`): case lifecycle with audit logging.
- Reporting (`aml_engine.reporting`): STR draft generation (JSON/text/PDF).
- API (`aml_engine.api`): FastAPI endpoints, dashboard, SSE.
- Persistence (`aml_engine.database`): SQLAlchemy models/repositories, SQLite/Postgres.
- Retrieval (`aml_engine.retrieval`): deterministic/local embedding + vector search over evidence chunks.
- Workers (`aml_engine.workers`): Celery tasks with sync fallback.
- MCP (`aml_engine.mcp_server`): read-only FastMCP tools.
- Notifications (`aml_engine.notifications`): webhook/Slack/Teams alerts.

## Data flow
Sources -> ingestion/validation -> graph/entity analysis -> rules -> risk scoring -> case/STR/reporting -> dashboard/API/MCP.

## Security and audit
- JWT auth with role checks.
- Audit log records case mutations and STR actions.
- Metrics endpoint can be restricted by env allowlist in production.
- Tenant context header (`X-Org-Id`) is accepted as a multi-tenancy hook (single-tenant default).

## Deployment
Docker Compose provides db (pgvector), redis, api, worker, mcp. Production should use managed Postgres, TLS termination, secret manager, and network-restricted metrics.
