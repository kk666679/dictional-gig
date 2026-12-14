from __future__ import annotations

from aml_engine.agents.base import AgentResult, AgentTask
from aml_engine.graph.factory import get_graph_repository
from aml_engine.graph.repository import extract_evidence_subgraph


class GraphAnalysisAgent:
    name: str = "graph_agent"
    description: str = "Provides graph/entity relationship context and evidence-subgraph shape."

    def run(self, task: AgentTask) -> AgentResult:
        entity_id = task.entity_id or task.context.get("entity_id")
        case_id = task.case_id or task.context.get("case_id")
        repo = get_graph_repository()
        if repo is None:
            subgraph = extract_evidence_subgraph(case_id=case_id, entity_id=entity_id)
            return AgentResult(
                agent=self.name,
                ok=True,
                summary="Graph repository not configured; returned DB-backed evidence subgraph.",
                data=subgraph.to_dict(),
                warnings=["graph_repository_unavailable_using_db_fallback"],
            )

        center = entity_id or case_id or "unknown"
        neighborhood = repo.get_neighborhood(center, hops=1, limit_nodes=50, limit_edges=100)
        data = {
            "case_id": case_id,
            "entity_id": entity_id,
            "mode": "neighborhood",
            "center_id": neighborhood.center_id,
            "hops": neighborhood.hops,
            "node_count": len(neighborhood.nodes),
            "edge_count": len(neighborhood.edges),
            "nodes": [{"id": n.id, "type": n.type, "properties": n.properties} for n in neighborhood.nodes[:25]],
            "edges": [
                {
                    "src": e.src,
                    "dst": e.dst,
                    "relationship": e.relationship,
                    "properties": e.properties,
                }
                for e in neighborhood.edges[:25]
            ],
            "metadata": neighborhood.metadata,
        }
        if len(neighborhood.nodes) == 0 and len(neighborhood.edges) == 0:
            subgraph = extract_evidence_subgraph(case_id=case_id, entity_id=entity_id)
            data["fallback_subgraph"] = subgraph.to_dict()
        return AgentResult(
            agent=self.name,
            ok=True,
            summary=f"Graph neighborhood assembled for {center} (nodes={len(neighborhood.nodes)}, edges={len(neighborhood.edges)}).",
            data=data,
        )
