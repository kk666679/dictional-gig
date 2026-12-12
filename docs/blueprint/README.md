# Agentic AML / MCP + Knowledge Graph + Multi-Agent Alignment (Blueprint)

This directory captures the **target architecture** described in the project blueprint and how it maps to this repository (`aml-transaction-intelligence`). It is the authoritative “why/how to evolve” note for implementation work.

## Principles (from blueprint)

- **MCP is the anti-corruption layer** between agents and backends; it stays thin. The **unit of work** becomes **investigation steps / primitives**, not CRUD passthrough.
- **Knowledge graph is a peer foundation** alongside domain services (not a replacement for DBs). It provides relational/evidence-grounded context: **entity resolution first**, then graph queries; expose **evidence subgraphs** (scoped, read-oriented) rather than open traversal.
- **Multi-agent is supervisor-mediated** with **maker-checker** separation, least privilege, and a **trust ladder** (L1→L4). Prefer **LangGraph-style** procedural/replayable orchestration for core pipelines; pair **MCP (agent↔tool)** with **A2A (agent↔agent)** when delegating.
- **Governance is first-class**: explainability via evidence refs/paths, replayable traces, prompt-injection treated as risk, hard limits (steps/time/cost/loops), immutable **action logs** as audit artifacts.

## Current repo state (ground truth)

| Area | Exists today | Notes |
|------|----------------|------|
| FastAPI API + dashboard | `src/aml_engine/api/` | Auth, RBAC helpers, tenant header hook (`X-Org-Id`), metrics, SSE dashboard |
| Domain modules | `analysis/`, `detection/`, `risk/`, `investigation/`, `reporting/`, `edd/`, `str_tracking/`, `intelligence/` | Monolith packages; pipeline in `scripts/run_pipeline.py` |
| MCP (read-only tools) | `src/aml_engine/mcp_server/server.py` (FastMCP) | Tools wrap DB reads today; should evolve toward **investigation primitives** |
| Graph analysis (in-memory) | `analysis/transaction_flow.py` (NetworkX), `analysis/mule_analysis.py`, `structuring_analysis.py`, `layering_analysis.py` | Useful but **not** a persistent KG with ER + temporal edges as described |
| Retrieval / evidence | `retrieval/`, `database/vector_models.py` | Embeddings + chunk search; complements graph evidence subgraphs |
| Workers / jobs | `workers/`, API `/jobs` | Celery optional; sync fallback |
| Config | `core/config.py`, `configs/*.yaml`, `.env.example` | Expanded; will gain `graph`, `agentic`, `orchestration` sections |
| Docs | `docs/architecture.md`, `detection_rules.md`, `investigation_workflow.md`, `operations.md` | Should link here and stay consistent |

## Target layering (conceptual)

```
Human Officer
  ↕ (escalation/approval)
Supervisor / Checker (orchestrator)  [agentic/orchestration/*]
  ↕
Specialist agents (roles)            [agentic/* + skills/*]
  ↕
MCP Server (investigation primitives, scoped)  [mcp_server/* + tools primitives]
  ↕
Domain services (authoritative)      [existing packages]
  ↕ + ↔
Knowledge Graph (KG) substrate       [graph/*]  +  Repositories (SQL/vector)
```

## Mapping: blueprint → repository locations

### Layer 0 — Knowledge graph
- **New/expanded:** `src/aml_engine/graph/`
  - `models.py` / schema docs: POLE+O-inspired nodes/edges, temporal + quantitative attrs (amount, direction, ts, channel, role).
  - `resolution.py`: entity resolution integration point (**must run before** graph queries).
  - `repository.py`: graph store adapter interface (Neo4j/Neptune/Kuzu/etc.) + no-op/in-memory stub for dev.
  - `evidence.py`: evidence subgraph extraction API (returns bounded, auditable structures + refs).
- **Config:** `configs/settings.yaml` section `graph:` (see `core/config.py` updates).
- **MCP resources (future):** expose scoped reads like `graph://case/{id}/evidence-subgraph`, `graph://entity/{id}/neighborhood` via MCP resource handlers (design now, implement incrementally).

### Layer 1 — Agentic MCP tool design
- **New:** `src/aml_engine/agentic/primitives.py` (or `mcp_server/primitives/`) defining **investigation primitive contracts** (inputs/outputs, evidence refs, audit fields). Keep existing `mcp_server/server.py` tools working; add a parallel “primitives” layer and migrate callers over time.
- **Examples (from blueprint):** `assemble_alert_context`, `trace_fund_flow`, `screen_entity`, `evaluate_typology`, `draft_investigation_narrative` — each returns structured + evidence references.
- **Governance hooks:** tool-level RBAC scopes (per-agent), untrusted-data tags in outputs, audit event emission on every invocation (align with `observability`/`audit_logs` patterns).

### Layer 2 — Multi-agent orchestration
- **New:** `src/aml_engine/orchestration/`
  - `roles.py`: agent role cards (mandate, tool envelope, evidence obligation, termination, autonomy level).
  - `supervisor.py`: routing + checkpointing + escalation stubs (LangGraph integration point later).
  - `checker.py`: maker-checker validation hooks.
- **Boundary:** MCP = agent→tool; **A2A** is a separate agent→agent protocol/integration (documented here, not fully wired in this repo yet).

## Agents / Skills / Evaluation / Harness (operational)

- **Agents:** defined as **harness-bound** executors with explicit agent cards; validate **model–harness pairs**. Prefer reading **action logs**, not transcripts, for compliance evaluation.
- **Skills:** versioned packages under `skills/` (prompt/procedure + tool binding + RAG/query notes + regulatory mapping + KPIs). MCP = *what*; skills = *how*. Require **Skill Lift** evidence before promotion (see `evaluation/`).
- **Evaluation:** three levels (skill lift, model–harness behavior, system/multi-agent). Continuous in CI; include adversarial/injection cases.
- **Harness:** context assembly, tool gating/format, step/approval limits, immutable structured action logs — the compliance instrument.

## Phased implementation (suggested)

1. **Phase 1 (graph grounding):** stand up `graph/` interfaces + config + read-only evidence-subgraph contracts; keep pipelines unchanged where possible.
2. **Phase 2 (agentic primitives):** introduce primitive contracts + RBAC metadata; shadow mode vs current tools.
3. **Phase 3 (multi-agent pilot):** supervisor+triage+graph+screening on bounded alerts, **L2** autonomy (prepare, human approves).
4. **Phase 4:** expand roles + checker + report drafting with human sign-off; L3 only with replayable evidence.
5. **Phase 5:** continuous eval/drift control, replay/audit exports aligned to traces.

## Non-goals in this scaffolding commit

- No production Neo4j/Neptune deployment wired by default.
- No mandatory LangGraph/A2A runtime dependency added unless required later; integration points are documented and stubbed.
- No change to legal/operational meaning: all outputs remain **review findings**, not determinations of guilt.

## Implementation notes (in this repository)

- **Config:** `GraphSection` / `AgenticSection` in `aml_engine.core.config`, YAML under `graph:` / `agentic:`, env `AML_GRAPH_*`, `AML_AGENTIC_*`. `validate_runtime_security` runs graph validation via `graph.validation.validate_graph_config`.
- **Graph:** `aml_engine.graph` (models, in-memory repo, evidence stub, `get_graph_repository`). `GET /graph/status` (role-gated) reports config + validation issues + repository availability.
- **Action audit:** `aml_engine.database.models_agent.AgentActionLogModel` + Alembic `0005_agent_actions.py`. Helper `aml_engine.observability.agent_actions.log_agent_action` (advisory by default when `require_action_log` true unless call site forces `strict=True`).
- **Primitives:** `aml_engine.agentic.services` wraps existing DB/retrieval reads; `aml_engine.agentic.policy` + `enforcement` for role/flag checks (scaffold). MCP server (`mcp_server.server`) calls primitives and emits action logs.
- **Intelligence config:** `GET /api/intelligence/config/status` includes `graph` and `agentic` snapshots.

## References in-repo

- `docs/architecture.md` (high-level layers)
- `docs/investigation_workflow.md` (human workflow)
- `docs/operations.md` (security/ops)

