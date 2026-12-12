"""Dashboard page built with the NiceGUI AI-SDK-style component layer.

Upgrades the AML dashboard by rendering live data and agent workflows through
the ported UI components.
"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Any

from nicegui import ui

from aml_engine.ui.base import install_shimmer_css
from aml_engine.ui.components import (
    EnvVarPanel,
    FileTree,
    MessageView,
    Terminal,
    agent,
    artifact,
    attachments,
    chain_of_thought,
    checkpoint,
    code_block,
    commit,
    confirmation,
    context_trigger,
    inline_citation,
    model_selector,
    open_in,
    plan,
    prompt_input,
    queue,
    reasoning,
    schema_display,
    snippet,
    sources,
    stack_trace,
    suggestions,
    task,
    test_results,
    tool,
)
from aml_engine.ui.models import (
    AgentModel,
    AgentToolSchema,
    ArtifactAction,
    ArtifactModel,
    AttachmentModel,
    AttachmentVariant,
    ChainOfThoughtModel,
    ChainStep,
    ChainStepStatus,
    CheckpointModel,
    CodeBlockModel,
    CommitFile,
    CommitModel,
    ContextUsageModel,
    EnvVar,
    FileTreeNode,
    HttpMethod,
    InlineCitationModel,
    CitationSource,
    MessageBranch,
    MessageModel,
    ModelOption,
    PlanModel,
    QueueItemStatus,
    QueueMessage,
    QueueMessagePart,
    QueueTodo,
    ReasoningModel,
    SchemaDisplayModel,
    SchemaParameter,
    SnippetModel,
    SourceModel,
    TaskItemModel,
    TaskModel,
    TestCaseModel,
    TestResultsSummaryModel,
    TestStatus,
    TestSuiteModel,
    ToolApproval,
    ToolPart,
    ToolState,
)


def build_dashboard_page() -> None:
    @ui.page("/")
    @ui.page("/dashboard")
    def _page() -> None:
        install_shimmer_css()
        ui.page_title("AML Dashboard")
        state: dict[str, Any] = {"loading": False, "agent_busy": False}

        with ui.column().classes("w-full max-w-7xl mx-auto gap-4 p-6"):
            with ui.row().classes("w-full items-center justify-between flex-wrap gap-2"):
                with ui.column().classes("gap-0"):
                    ui.label("AML Intelligence Dashboard").classes("text-2xl font-semibold")
                    ui.label("Review-support UI. No legal determination of guilt. Human review required for filing actions.").classes("text-xs text-grey-6")
                with ui.row().classes("gap-2 items-center flex-wrap"):
                    ui.link("Agent workspace", "/ui/workspace").classes("text-sm")
                    ui.link("STR review", "/ui/str-review").classes("text-sm")
                    ui.link("Legacy dashboard", "/legacy", new_tab=True).classes("text-sm")
                    refresh_btn = ui.button("Refresh", icon="refresh").props("outline")

            with ui.row().classes("w-full items-center gap-2 flex-wrap"):
                checkpoint(CheckpointModel(label="Data loaded", tooltip="Dashboard metrics refreshed"))
                checkpoint(CheckpointModel(label="Evidence linked", tooltip="Alerts/entities include evidence refs"))
                checkpoint(CheckpointModel(label="HITL gate active", tooltip="Filing requires reviewer approval"))

            plan(PlanModel(
                title="Live dashboard refresh",
                description="Loads AML dashboard data and renders componentized operational views.",
                is_streaming=False,
                steps=["Fetch summary/insights/alerts/entities/graph", "Render KPI + risk queue", "Render agent/evidence/audit panels"],
            ))

            kpi_row = ui.row().classes("w-full gap-3 flex-wrap")
            insights_col = ui.column().classes("w-full gap-2")
            graph_col = ui.column().classes("w-full gap-2")
            alerts_col = ui.column().classes("w-full gap-2")
            tools_col = ui.column().classes("w-full gap-2")
            code_host = ui.column().classes("w-full")
            trace = Terminal(title="Dashboard trace")

            with ui.row().classes("w-full gap-4 items-start flex-wrap"):
                with ui.column().classes("flex-1 min-w-[340px] gap-4"):
                    ui.label("Operational overview").classes("text-sm font-medium text-grey-7")
                    kpi_host = ui.column().classes("w-full gap-2")
                    with kpi_host:
                        kpi_row
                    ui.label("Analyst tasks").classes("text-sm font-medium text-grey-7")
                    task(TaskModel(title="Dashboard triage checklist", default_open=True, items=[
                        TaskItemModel(label="Review untriaged high-risk alerts", files=["/api/dashboard/recent-alerts", "/api/dashboard/top-entities"]),
                        TaskItemModel(label="Validate entity context before escalation", files=["/api/dashboard/entity/{entity_id}"]),
                        TaskItemModel(label="Confirm filing decision is human-approved", files=["/ui/str-review"]),
                    ]))
                    queue(
                        messages=[QueueMessage(parts=[QueueMessagePart(type="text", text="Refresh dashboard data")])],
                        todos=[
                            QueueTodo(title="Check open alerts", status=QueueItemStatus.PENDING),
                            QueueTodo(title="Review top entities", status=QueueItemStatus.PENDING),
                            QueueTodo(title="Confirm STR decisions are gated", status=QueueItemStatus.COMPLETED),
                        ],
                    )
                with ui.column().classes("flex-1 min-w-[340px] gap-4"):
                    ui.label("Reasoning / explainability").classes("text-sm font-medium text-grey-7")
                    reasoning(ReasoningModel(
                        content="This dashboard summarizes rule-based findings, risk scores, and case metrics. It does not determine guilt; analysts must review evidence before action.",
                        is_streaming=False,
                        duration_seconds=1,
                    ))
                    chain_of_thought(ChainOfThoughtModel(steps=[
                        ChainStep(label="Load real metrics from dashboard API", status=ChainStepStatus.COMPLETE),
                        ChainStep(label="Surface top risk/entities and alerts", status=ChainStepStatus.COMPLETE),
                        ChainStep(label="Require human approval for filing actions", status=ChainStepStatus.ACTIVE),
                    ], default_open=True))
                    with ui.expansion("Dashboard API schema (preview)", icon="api").classes("w-full border rounded"):
                        schema_display(SchemaDisplayModel(
                            method=HttpMethod.GET,
                            path="/api/dashboard/summary",
                            description="Returns live dashboard counters for the current tenant/user context.",
                            parameters=[SchemaParameter(name="Authorization", type="Bearer token", required=False, location="header", description="Required in secured deployments")],
                            response_body=[],
                        ))

            with ui.row().classes("w-full gap-4 items-start flex-wrap"):
                with ui.column().classes("flex-1 min-w-[340px] gap-2"):
                    ui.label("Insights").classes("text-sm font-medium text-grey-7")
                    insights_col
                with ui.column().classes("flex-1 min-w-[340px] gap-2"):
                    ui.label("Flow graph snapshot").classes("text-sm font-medium text-grey-7")
                    graph_col

            with ui.row().classes("w-full gap-4 items-start flex-wrap"):
                with ui.column().classes("flex-1 min-w-[340px] gap-2"):
                    ui.label("Recent alerts (componentized)").classes("text-sm font-medium text-grey-7")
                    alerts_col
                with ui.column().classes("flex-1 min-w-[340px] gap-2"):
                    ui.label("Top entities / tool-style detail cards").classes("text-sm font-medium text-grey-7")
                    tools_col

            with ui.card().classes("w-full gap-3").props("flat bordered"):
                ui.label("Agent quick run (dashboard)").classes("text-sm font-medium text-grey-7")
                ui.label("Runs the orchestrator and renders plan/tool outputs with the same UI components.").classes("text-xs text-grey-6")
                with ui.row().classes("w-full gap-2 flex-wrap"):
                    case_input = ui.input("Case ID (optional)").props("dense outlined").classes("w-56")
                    entity_input = ui.input("Entity ID (optional)").props("dense outlined").classes("w-56")
                agent_results = ui.column().classes("w-full gap-3")

                async def handle_agent_submit(text: str) -> None:
                    if state["agent_busy"]:
                        ui.notify("Agent request already running", type="warning")
                        return
                    state["agent_busy"] = True
                    try:
                        with agent_results:
                            ui.chat_message(text, name="You", sent=True)
                            plan(PlanModel(title="Dashboard agent run", description="Supervisor-selected plan", is_streaming=False,
                                           steps=["Plan", "Execute agents", "Render evidence-linked result"]))
                            chain_of_thought(ChainOfThoughtModel(steps=[
                                ChainStep(label="Accept dashboard prompt", status=ChainStepStatus.COMPLETE),
                                ChainStep(label="Run orchestrator", status=ChainStepStatus.ACTIVE),
                                ChainStep(label="Render outputs", status=ChainStepStatus.PENDING),
                            ], default_open=True))
                        payload = {
                            "goal": text,
                            "question": text,
                            "case_id": (case_input.value or "").strip() or None,
                            "entity_id": (entity_input.value or "").strip() or None,
                            "context": {"source": "dashboard-ui"},
                        }
                        trace.write(f"$ orchestrator.run {json.dumps(payload, default=str)}\n")
                        data = await _run_agents(payload)
                        _render_agent_result(agent_results, data, trace)
                    except Exception as e:
                        trace.write(f"[agent-error] {e}\n")
                        with agent_results:
                            ui.label(f"Agent run failed: {e}").classes("text-sm text-red-7")
                        ui.notify(f"Agent run failed: {e}", type="negative")
                    finally:
                        state["agent_busy"] = False

                prompt_input(on_submit=handle_agent_submit, placeholder="Ask the AML agent from the dashboard...")
                suggestions([
                    "Triage highest-risk entities and explain why",
                    "Summarize recent alerts and recommend next review step",
                    "Draft SAR narrative for case CASE-API-1",
                ], on_click=lambda s: asyncio.create_task(handle_agent_submit(s)))

            with ui.row().classes("w-full gap-4 items-start flex-wrap"):
                with ui.column().classes("flex-1 min-w-[340px] gap-2"):
                    ui.label("Agent visibility").classes("text-sm font-medium text-grey-7")
                    for a in _agent_cards():
                        agent(a)
                    with ui.row().classes("items-center gap-2"):
                        ui.label("Model selector:").classes("text-xs text-grey-6")
                        model_selector([
                            ModelOption(provider="internal", model_id="deterministic", name="Deterministic (default)"),
                            ModelOption(provider="internal", model_id="configured-llm", name="Configured LLM (PII-gated)"),
                        ], current="deterministic", on_change=lambda m: ui.notify(f"Model selection: {m.name}"))
                        context_trigger(ContextUsageModel(used_tokens=0, max_tokens=8192, input_tokens=0, output_tokens=0, model_id="deterministic"))

                    ui.label("Evidence / attachments").classes("text-sm font-medium text-grey-7")
                    attachments([
                        AttachmentModel(filename="dashboard-summary.json", media_type="application/json", url="#"),
                        AttachmentModel(filename="case-evidence.pdf", media_type="application/pdf", url="#"),
                    ], variant=AttachmentVariant.LIST)
                    FileTree(FileTreeNode(path="evidence", name="evidence", is_folder=True, children=[
                        FileTreeNode(path="evidence/cases", name="cases", is_folder=True, children=[
                            FileTreeNode(path="evidence/cases/CASE-API-1/summary.json", name="summary.json"),
                            FileTreeNode(path="evidence/cases/CASE-API-1/transactions.csv", name="transactions.csv"),
                        ]),
                        FileTreeNode(path="evidence/exports", name="exports", is_folder=True, children=[
                            FileTreeNode(path="evidence/exports/flow_graph.graphml", name="flow_graph.graphml"),
                        ]),
                    ]), default_expanded={"evidence", "evidence/cases"})

                with ui.column().classes("flex-1 min-w-[340px] gap-2"):
                    ui.label("STR draft / artifact").classes("text-sm font-medium text-grey-7")
                    artifact(ArtifactModel(
                        title="STR Draft (preview)",
                        description="Draft only. Requires reviewer approval before any filing action.",
                        content="## Narrative (Draft)\n\nIndicators require analyst review. This is not a legal determination of guilt.\n\n- Validate entities and transactions\n- Confirm typology evidence\n- Record reviewer decision",
                        content_type="markdown",
                        status="pending_review",
                    ), actions=[
                        ArtifactAction(id="approve", label="Approve", icon="check", kind="primary"),
                        ArtifactAction(id="reject", label="Reject", icon="close", kind="danger"),
                    ], on_action=lambda aid, art: ui.notify(f"{aid} selected for {art.id} (UI preview)"))

                    ui.label("Message / citation preview").classes("text-sm font-medium text-grey-7")
                    MessageView(MessageModel(role="assistant", content="Risk summary includes cited evidence [1].", branches=[
                        MessageBranch(content="Risk summary includes cited evidence [1]."),
                        MessageBranch(content="Alternative summary: review required; evidence cited [1]."),
                    ]))
                    with ui.row().classes("items-center gap-1 text-sm"):
                        ui.label("Citation:")
                        inline_citation(InlineCitationModel(sources=[CitationSource(title="Case evidence", url="/legacy", description="Evidence reference placeholder")]))

                    ui.label("Audit / config / evaluation").classes("text-sm font-medium text-grey-7")
                    commit(CommitModel(
                        hash="ui-dashboard",
                        message="Mounted NiceGUI dashboard and agent workspace",
                        author="system",
                        author_initials="SY",
                        date=datetime.now(timezone.utc),
                        files=[CommitFile(path="src/aml_engine/ui/pages/dashboard.py", status="added", additions=1), CommitFile(path="src/aml_engine/api/main.py", status="modified", additions=1)],
                    ))
                    EnvVarPanel([
                        EnvVar(name="AML_UI_ENABLED", value="1"),
                        EnvVar(name="AML_UI_STORAGE_SECRET", value="configured"),
                        EnvVar(name="AML_LLM_ENABLED", value="config-dependent"),
                    ])
                    test_results(TestResultsSummaryModel(passed=0, failed=0, skipped=2, total=2), [
                        TestSuiteModel(name="UI smoke (manual/CI)", status=TestStatus.SKIPPED, tests=[
                            TestCaseModel(name="Dashboard components render", status=TestStatus.SKIPPED),
                            TestCaseModel(name="HITL confirmation visible", status=TestStatus.SKIPPED),
                        ])
                    ])

            with ui.expansion("Raw summary payload", icon="code").classes("w-full border rounded"):
                code_host
            with ui.expansion("Agent trace", icon="terminal").classes("w-full border rounded"):
                trace

            ui.label("Quick actions").classes("text-sm font-medium text-grey-7")
            suggestions([
                "Refresh dashboard",
                "Open agent workspace",
                "Open STR review page",
                "Open legacy dashboard",
            ], on_click=lambda s: ui.open('/ui/workspace' if 'workspace' in s.lower() else '/ui/str-review' if 'str' in s.lower() else '/legacy' if 'legacy' in s.lower() else '/ui/'))

            with ui.row().classes("items-center gap-2"):
                ui.label("Escalation:").classes("text-xs text-grey-6")
                open_in("Dashboard review", actions={
                    "Open agent workspace": lambda _: ui.open('/ui/workspace'),
                    "Open STR review": lambda _: ui.open('/ui/str-review'),
                    "Open legacy dashboard": lambda _: ui.open('/legacy'),
                })

            confirmation(
                approval=ToolApproval(id="dashboard-filing-gate"),
                state=ToolState.APPROVAL_REQUESTED,
                title="Filing actions remain human-gated",
                description="The dashboard can surface candidates, but STR/SAR filing requires explicit reviewer approval and audit logging.",
                on_decide=lambda d: ui.notify("Approval recorded in UI session only (wire to backend audit/action endpoint).", type="positive" if d.approved else "warning"),
                request_label="Acknowledge gate",
                reject_label="Reject",
            )

            async def refresh() -> None:
                if state["loading"]:
                    return
                state["loading"] = True
                trace.write("$ load dashboard data\n")
                try:
                    summary, insights, alerts, entities, graph = await asyncio.to_thread(_load_dashboard_data)
                    _render_kpis(kpi_row, summary)
                    _render_insights(insights_col, insights)
                    _render_alerts(alerts_col, alerts)
                    _render_entities(tools_col, entities)
                    _render_graph(graph_col, graph)
                    code_host.clear()
                    with code_host:
                        code_block(CodeBlockModel(code=json.dumps(summary, indent=2, default=str), language="json", filename="dashboard-summary.json"))
                    trace.write(f"summary keys={list(summary.keys())} alerts={len(alerts)} entities={len(entities)}\n")
                except Exception as e:
                    trace.write(f"[error] {e}\n")
                    with ui.column().classes("w-full"):
                        stack_trace(str(e))
                    ui.notify(f"Dashboard load failed: {e}", type="negative")
                finally:
                    state["loading"] = False

            refresh_btn.on("click", refresh)
            ui.timer(0.1, refresh, once=True)


def _agent_cards() -> list[AgentModel]:
    try:
        from aml_engine.agents.registry import default_registry

        cards: list[AgentModel] = []
        for item in default_registry().list()[:4]:
            cards.append(AgentModel(
                name=str(item.get("name")),
                model="deterministic/configured",
                instructions=str(item.get("description") or ""),
                tools=[AgentToolSchema(name=t, description="Scoped MCP/agent capability") for t in (item.get("mcp_tool_scope") or [])[:6]],
                status="ok",
            ))
        return cards or [AgentModel(name="orchestrator", model="deterministic-supervisor", instructions="No agents registered.", status="blocked")]
    except Exception:
        return [AgentModel(name="orchestrator", model="deterministic-supervisor", instructions="Agent registry unavailable.", status="error")]


async def _run_agents(payload: dict[str, Any]) -> dict[str, Any]:
    import asyncio

    from aml_engine.agents.base import AgentTask
    from aml_engine.agents.multi_agent import MultiAgentOrchestrator

    def _run() -> dict[str, Any]:
        orch = MultiAgentOrchestrator()
        task = AgentTask(
            goal=payload.get("goal") or "",
            case_id=payload.get("case_id"),
            entity_id=payload.get("entity_id"),
            alert_id=payload.get("alert_id"),
            question=payload.get("question"),
            context=payload.get("context") or {},
        )
        result = orch.run(task)
        return result.to_dict()

    return await asyncio.to_thread(_run)


def _render_agent_result(container: ui.column, data: dict[str, Any], trace: Terminal) -> None:
    with container:
        plan_names = data.get("plan") or []
        if plan_names:
            ui.label("Plan: " + " → ".join(plan_names)).classes("text-xs text-grey-7")
        for item in data.get("results") or []:
            tool(ToolPart(
                type=f"tool-{item.get('agent', 'agent')}",
                tool_name=item.get("agent"),
                state=ToolState.OUTPUT_AVAILABLE if item.get("ok") else ToolState.OUTPUT_ERROR,
                input={"agent": item.get("agent")},
                output={
                    "summary": item.get("summary"),
                    "evidence_count": len(item.get("evidence") or []),
                    "warnings": item.get("warnings") or [],
                },
                error_text=None if item.get("ok") else str(item.get("summary") or "Agent failed"),
            ))
            trace.write(f"[{item.get('agent')}] ok={item.get('ok')} {item.get('summary', '')}\n")

        citations: list[SourceModel] = []
        for item in data.get("results") or []:
            for ev in (item.get("evidence") or []):
                if isinstance(ev, dict):
                    title = str(ev.get("source_name") or ev.get("type") or ev.get("entity_id") or "evidence")
                    href = str(ev.get("source_path") or ev.get("href") or "#")
                    citations.append(SourceModel(title=title, href=href))
        seen: set[tuple[str, str]] = set()
        uniq: list[SourceModel] = []
        for c in citations:
            key = (c.title, c.href)
            if key in seen:
                continue
            seen.add(key)
            uniq.append(c)
        if uniq:
            sources(uniq[:12])

        ui.markdown(str(data.get("summary") or "No summary returned.")).classes("text-sm")
        ui.label(str(data.get("disclaimer") or "Review-support output only; not a legal determination of guilt.")).classes("text-xs text-grey-6")

        if "report_agent" in (data.get("plan") or []):
            confirmation(
                approval=ToolApproval(id=f"str-{(data.get('results') or [{}])[-1].get('agent','review')}"),
                state=ToolState.APPROVAL_REQUESTED,
                title="File STR draft/package?",
                description="Human approval required. Filing/submission actions must be confirmed by an authorized reviewer and recorded in audit logs.",
                on_decide=lambda d: ui.notify(
                    "Approved for filing workflow" if d.approved else "Rejected - no filing action taken",
                    type="positive" if d.approved else "warning",
                ),
                request_label="Approve and continue",
                reject_label="Reject",
            )


def _load_dashboard_data() -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    from sqlalchemy import select

    from aml_engine.api.routes.dashboard import _latest_risk_map, _summary
    from aml_engine.database.connection import session_scope
    from aml_engine.database.models import CompanyModel, DetectionFindingModel, RiskAssessmentModel, TransactionModel

    summary = _summary()
    with session_scope() as s:
        findings = [f for f in s.scalars(select(DetectionFindingModel)).all() if f.status == "REVIEW_REQUIRED"]
        findings.sort(key=lambda f: f.id, reverse=True)
        alerts = [{
            "id": f.id,
            "rule_id": f.rule_id,
            "transaction_id": f.transaction_id,
            "entity_id": f.entity_id,
            "evidence": f.evidence,
            "triage_status": getattr(f, "triage_status", "NEW"),
        } for f in findings[:12]]

        risks = _latest_risk_map(s)
        companies = {c.company_id: c for c in s.scalars(select(CompanyModel)).all()}
        ranked = sorted(risks.values(), key=lambda r: float(r.score), reverse=True)[:10]
        entities = [{
            "entity_id": r.entity_id,
            "name": companies.get(r.entity_id).company_name if r.entity_id in companies else r.entity_id,
            "score": float(r.score),
            "classification": r.classification,
            "suspected": bool(companies.get(r.entity_id).suspected_gambling_link) if r.entity_id in companies else False,
        } for r in ranked]

        txns = s.scalars(select(TransactionModel)).all()
        nodes: dict[str, dict[str, Any]] = {}
        edges: dict[tuple[str, str], int] = {}
        for t in txns:
            for acc in (t.source_account, t.destination_account):
                if acc not in nodes:
                    c = companies.get(acc)
                    rr = risks.get(acc)
                    nodes[acc] = {"id": acc, "label": c.company_name if c else acc, "risk": float(rr.score) if rr else 0.0, "suspected": bool(c.suspected_gambling_link) if c else False}
            k = (t.source_account, t.destination_account)
            edges[k] = edges.get(k, 0) + 1
        graph = {"nodes": list(nodes.values())[:40], "edges": [{"source": a, "target": b, "count": c} for (a, b), c in list(edges.items())[:60]]}

    insights = _build_insights(summary, entities, alerts)
    return summary, insights, alerts, entities, graph


def _build_insights(summary: dict[str, Any], entities: list[dict[str, Any]], alerts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if alerts:
        out.append({"severity": "warning", "title": f"{len(alerts)} recent review-required alert(s)", "detail": "Open alerts require analyst triage and evidence review."})
    high = [e for e in entities if e.get("classification") == "HIGH"]
    if high:
        out.append({"severity": "critical", "title": f"{len(high)} HIGH-risk entities in top list", "detail": "Prioritize review; scores are rule-based indicators, not guilt determinations."})
    if summary.get("cases_without_str"):
        out.append({"severity": "info", "title": f"{summary['cases_without_str']} case(s) without STR artifact", "detail": "Review case outcomes and document decisions."})
    if not out:
        out.append({"severity": "info", "title": "No active indicators", "detail": "No review-required alerts in the current snapshot."})
    return out


def _render_kpis(container: ui.row, summary: dict[str, Any]) -> None:
    container.clear()
    items = [
        ("Transactions", summary.get("transactions_total", 0)),
        ("Open alerts", summary.get("alerts_open", 0)),
        ("Untriaged", summary.get("alerts_untriaged", 0)),
        ("High risk", summary.get("high_risk_entities", 0)),
        ("Open cases", summary.get("cases_open", 0)),
        ("Pending actions", summary.get("pending_compliance_actions", 0)),
    ]
    with container:
        for label, value in items:
            with ui.card().classes("min-w-[150px] flex-1").props("flat bordered"):
                ui.label(label).classes("text-xs text-grey-6")
                ui.label(str(value)).classes("text-2xl font-semibold")


def _render_insights(container: ui.column, insights: list[dict[str, Any]]) -> None:
    container.clear()
    with container:
        for item in insights:
            sev = item.get("severity", "info")
            color = {"critical": "red", "warning": "orange", "info": "blue"}.get(sev, "grey")
            with ui.card().classes("w-full").props("flat bordered"):
                with ui.row().classes("items-center gap-2"):
                    ui.badge(sev.upper()).props(f"color={color}")
                    ui.label(str(item.get("title", ""))).classes("text-sm font-medium")
                ui.label(str(item.get("detail", ""))).classes("text-xs text-grey-7")


def _render_alerts(container: ui.column, alerts: list[dict[str, Any]]) -> None:
    container.clear()
    with container:
        if not alerts:
            ui.label("No review-required alerts.").classes("text-sm text-grey-6")
            return
        for a in alerts[:10]:
            tool(ToolPart(
                type=f"tool-alert-{a.get('rule_id','rule')}",
                tool_name=f"alert:{a.get('rule_id')}",
                state=ToolState.OUTPUT_AVAILABLE,
                input={"alert_id": a.get("id"), "entity_id": a.get("entity_id"), "transaction_id": a.get("transaction_id")},
                output={"triage_status": a.get("triage_status"), "evidence": a.get("evidence")},
            ))


def _render_entities(container: ui.column, entities: list[dict[str, Any]]) -> None:
    container.clear()
    with container:
        if not entities:
            ui.label("No scored entities.").classes("text-sm text-grey-6")
            return
        for e in entities[:10]:
            tool(ToolPart(
                type="tool-entity-risk",
                tool_name=str(e.get("entity_id")),
                state=ToolState.OUTPUT_AVAILABLE,
                input={"name": e.get("name"), "suspected": e.get("suspected")},
                output={"score": e.get("score"), "classification": e.get("classification")},
            ))


def _render_graph(container: ui.column, graph: dict[str, Any]) -> None:
    container.clear()
    with container:
        nodes = graph.get("nodes") or []
        edges = graph.get("edges") or []
        ui.label(f"Nodes: {len(nodes)} | Edges: {len(edges)}").classes("text-xs text-grey-7")
        if nodes:
            top = sorted(nodes, key=lambda n: float(n.get('risk', 0)), reverse=True)[:8]
            sources([SourceModel(title=f"{n.get('label')} (risk {float(n.get('risk',0)):.2f})", href=f"#entity-{n.get('id')}") for n in top])
        with ui.expansion("Graph sample (JSON)", icon="hub").classes("w-full border rounded"):
            code_block(CodeBlockModel(code=json.dumps({"nodes": nodes[:10], "edges": edges[:10]}, indent=2, default=str), language="json", filename="flow-graph-sample.json"))
        snippet(SnippetModel(label="Export", code="GET /api/dashboard/flow-graph/export?format=graphml"))
