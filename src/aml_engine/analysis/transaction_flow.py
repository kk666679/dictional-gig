"""Transaction flow analysis utilities."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import Iterable

import networkx as nx

from aml_engine.entities.transaction import Transaction


class TransactionFlowAnalyzer:
    """Build and query a directed transaction graph."""

    def __init__(self) -> None:
        self.graph = nx.DiGraph()

    def build_graph(self, transactions: Iterable[Transaction]) -> nx.DiGraph:
        """Build a directed graph from transactions.

        Args:
            transactions: Transaction entities.

        Returns:
            A populated NetworkX directed graph.
        """
        graph = nx.DiGraph()
        for txn in transactions:
            graph.add_node(txn.source_account, type="account")
            graph.add_node(txn.destination_account, type="account")
            graph.add_edge(
                txn.source_account,
                txn.destination_account,
                transaction_id=txn.transaction_id,
                amount=float(txn.amount),
                currency=txn.currency,
                transaction_time=txn.transaction_time.isoformat(),
                payment_channel=txn.payment_channel,
                purpose=txn.transaction_purpose,
            )
        self.graph = graph
        return graph

    def account_summary(self, account_id: str) -> dict[str, float | int]:
        """Compute inflow/outflow summary for an account.

        Args:
            account_id: Account identifier.

        Returns:
            Summary metrics for the account.
        """
        inflow = 0.0
        outflow = 0.0
        in_count = 0
        out_count = 0
        if account_id not in self.graph:
            return {
                "account_id": account_id,
                "inflow_total": 0.0,
                "outflow_total": 0.0,
                "in_count": 0,
                "out_count": 0,
                "net_flow": 0.0,
            }
        for _, _, data in self.graph.in_edges(account_id, data=True):
            inflow += float(data.get("amount", 0.0))
            in_count += 1
        for _, _, data in self.graph.out_edges(account_id, data=True):
            outflow += float(data.get("amount", 0.0))
            out_count += 1
        return {
            "account_id": account_id,
            "inflow_total": round(inflow, 2),
            "outflow_total": round(outflow, 2),
            "in_count": in_count,
            "out_count": out_count,
            "net_flow": round(inflow - outflow, 2),
        }

    def total_volume(self) -> float:
        """Return total transaction volume in the graph."""
        return round(sum(float(data.get("amount", 0.0)) for _, _, data in self.graph.edges(data=True)), 2)


    def to_graphml(self, path: str) -> str:
        nx.write_graphml(self.graph, path)
        return path

    def to_gexf(self, path: str) -> str:
        nx.write_gexf(self.graph, path)
        return path
