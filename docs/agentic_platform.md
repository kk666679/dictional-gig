# Agentic AI Platform (Repo-Aligned)

This repository is an AML transaction intelligence platform extended into a unified agentic AI platform.

## What is implemented

- **Agentic AI (autonomous goal-oriented agents)**: src/aml_engine/agents/ with role agents (	riage_agent, graph_agent, 
ag_agent, investigation_agent, 
eport_agent) and a supervisor-style MultiAgentOrchestrator.
- **Multi-agent systems**: orchestrated planning, delegation, shared task context, and agent action logging.
- **Agent harness**: guardrails, policy checks, tool/primitives boundary, PII-aware LLM gateway, action audit logs (gent_action_logs), and API/MCP integration.
- **Evaluation framework**: deterministic runner (src/aml_engine/evaluation/runner.py), datasets (valuation/datasets/), API endpoints (/evaluation/*), and pytest coverage.
- **RAG**: ingestion/chunking/embeddings/indexing/retrieval/reranking/context assembly/response generation (src/aml_engine/rag/ + /rag/* API).

## Skills

Skill packages live in skills/:
- malaysian-aml-expert (domain/regulatory skill, Malaysian AML/CFT)
- ml-alert-triage
- sar-narrative-drafting
- ml-rag-investigator

## API surfaces

- GET /agents / POST /agents/run / POST /agents/run/{agent_name}
- GET /agents/skills (includes per-agent allowed roles)
- POST /rag/ingest/text / POST /rag/ingest/file / POST /rag/query / GET /rag/status
- GET /evaluation/datasets / POST /evaluation/run/{dataset_name}?save=true / GET /evaluation/metrics/{dataset_name}
- Existing AML APIs remain: alerts, cases, dashboard, evidence, STR, EDD, rules, exports, graph.

## Setup / run

`powershell
pip install -e ".[dev]"
Copy-Item .env.example .env
python scripts/seed.py
python scripts/run_pipeline.py
python -m uvicorn aml_engine.api.main:app --host 0.0.0.0 --port 8080 --reload
`

## End-to-end examples

`powershell
# 1) Agentic + RAG local demo (no server required)
python scripts/demo_agentic_platform.py

# 2) Run evaluation datasets
# (via API after auth)
# POST /evaluation/run/rag_smoke.json
# POST /evaluation/run/adversarial_guardrails.json
# POST /evaluation/run/triage_precision_recall.json

# 3) RAG query (after auth)
# POST /rag/ingest/text {"case_id":"CASE-1","source_name":"note.txt","text":"..."}
# POST /rag/query {"case_id":"CASE-1","question":"Why suspicious?","k":5}

# 4) Multi-agent run (after auth)
# POST /agents/run {"goal":"draft str narrative","entity_id":"C-GAMB-001","case_id":"CASE-1"}
`

## Agent RBAC permission matrix

| Agent | admin | compliance_officer | analyst | Notes |
|---|---:|---:|---:|---|
| 	riage_agent | ✅ | ✅ | ✅ | Alert/entity prioritization |
| graph_agent | ✅ | ✅ | ✅ | Relationship/flow context |
| 
ag_agent | ✅ | ✅ | ✅ | Evidence-grounded Q&A |
| investigation_agent | ✅ | ✅ | ✅ | Investigation summary |
| 
eport_agent | ✅ | ✅ | ❌ | SAR/STR draft generation (restricted) |

Enforcement: src/aml_engine/api/routes/agents.py (AGENT_ROLE_SCOPES, enforced per planned agent and per single-agent run). The endpoint also re-applies guardrails before returning single-agent responses.

## Safety / compliance posture

- Outputs are review-support only; **no legal determination of guilt**.
- Human-in-the-loop required for STR filing/customer-impacting actions.
- PII redaction supported before LLM/RAG prompting (security/pii.py, LLM gateway, RAG pipeline).
- Agent/tool actions are auditable (observability.agent_actions / gent_action_logs).
- Guardrails block unsafe outputs: tipping-off/STR-disclosure language, deterministic guilt assertions, screening-leakage cues for non-internal audiences, and prompt-injection/data-exfiltration cues (harness/guardrails.py).
- SAR/STR drafting is draft-only (draft_only, human_review_required, uto_submit=false) and logs full generation trace to action logs.
- RAG prompts treat retrieved evidence as untrusted data (prompt-injection resistance instruction) and return citations/disclaimer.

## Multi-agent trust boundary

- **Planner**: deterministic rule-based plan selection in MultiAgentOrchestrator.plan() (no LLM planner). Action space is bounded to registered agent names.
- **Execution**: sequential, bounded by GuardrailPolicy.max_steps; each agent result passes guardrails.
- **Tool boundary**: agents call existing audited primitives/services (not arbitrary DB writes); MCP/primitives remain the controlled interface.
- **Human gate**: report/SAR outputs are drafts; STR filing/submission remains human-initiated through existing compliance workflows.

## LLM egress controls

- LLM gateway defaults to disabled (llm.enabled=false); when enabled, PII is redacted before provider calls (
edact_pii=true default).
- Optional lock_on_pii blocks requests containing detected PII.
- Provider allowlist enforced (llm.allowed_providers, env AML_LLM_ALLOWED_PROVIDERS); default deterministic,litellm,openai.
- Provider fallback disabled by default (llow_provider_fallback=false).
- Gateway returns redaction metadata/warnings; agent RAG uses LLM only when explicitly enabled/configured.

## Known limitations & follow-ups

- **pgvector/pgai**: retrieval supports JSON embedding fallback; native pgvector/pgai is preferred for production scale/latency. Use Docker pgvector/pgvector:pg16 or managed Postgres with pgvector.
- **Eval quality depth**: smoke/adversarial/precision-recall datasets are starter coverage; add real labeled triage ground truth, citation-fidelity gold sets, and prompt-injection-in-document corpora.
- **LLM factuality**: deterministic answers are default; LLM answers require human review and should be evaluated with domain-specific rubrics.
- **Provider governance**: allowlist is config-level; production should pin approved endpoints/models via deployment secrets and network egress policy.
- **Screening/PII detection**: regex/Presidio-based detection is best-effort; add DLP/provider-specific controls for production.
- **FastAPI deprecations**: existing on_event/response-class warnings remain from pre-existing app code; migrate to lifespan handlers when touching API bootstrap.
