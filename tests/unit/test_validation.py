from datetime import datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from aml_engine.validation.schema import TransactionSchema


def test_transaction_schema_valid():
    txn = {
        "transaction_id": "tx1",
        "source_account": "acc1",
        "destination_account": "acc2",
        "amount": Decimal("10.00"),
        "currency": "MYR",
        "transaction_time": datetime.now(timezone.utc),
        "payment_channel": "ewallet_transfer",
        "transaction_reference": "REF-1",
        "merchant_id": "M-1",
        "transaction_purpose": "invoice",
    }
    s = TransactionSchema.model_validate(txn)
    assert s.transaction_id == "tx1"
    assert s.amount == Decimal("10.00")
    assert s.currency == "MYR"


def test_transaction_schema_invalid_amount():
    txn = {
        "transaction_id": "tx1",
        "source_account": "acc1",
        "destination_account": "acc2",
        "amount": "not-a-number",
        "currency": "MYR",
        "transaction_time": datetime.now(timezone.utc),
        "payment_channel": "ew",
    }
    with pytest.raises(ValidationError):
        TransactionSchema.model_validate(txn)


def test_transaction_schema_invalid_currency():
    txn = {
        "transaction_id": "tx1",
        "source_account": "acc1",
        "destination_account": "acc2",
        "amount": Decimal("10.00"),
        "currency": "RM",  # too short / not ISO-like 3 letters
        "transaction_time": datetime.now(timezone.utc),
        "payment_channel": "ew",
    }
    with pytest.raises(ValidationError):
        TransactionSchema.model_validate(txn)
