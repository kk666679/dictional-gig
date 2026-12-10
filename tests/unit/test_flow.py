"""Unit tests for flow analysis."""

from datetime import datetime, timezone
from decimal import Decimal

import pytest

from aml_engine.analysis.transaction_flow import TransactionFlowAnalyzer
from aml_engine.entities.transaction import Transaction


def test_build_graph_and_summary():
    now = datetime.now(timezone.utc)
    txns = [
        Transaction(
            transaction_id="a",
            source_account="A",
            destination_account="B",
            amount=Decimal("3000"),
            currency="MYR",
            transaction_time=now,
            payment_channel="w",
        ),
        Transaction(
            transaction_id="b",
            source_account="B",
            destination_account="C",
            amount=Decimal("3000"),
            currency="MYR",
            transaction_time=now + __import__('datetime').timedelta(minutes=20),
            payment_channel="w",
        ),
        Transaction(
            transaction_id="c",
            source_account="C",
            destination_account="D",
            amount=Decimal("3000"),
            currency="MYR",
            transaction_time=now + __import__('datetime').timedelta(minutes=40),
            payment_channel="w",
        ),
    ]
    analyzer = TransactionFlowAnalyzer()
    analyzer.build_graph(txns)
    graph = analyzer.graph
    nodes = list(graph.nodes())
    assert any(n == "A" for n in nodes)
