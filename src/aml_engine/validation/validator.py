"""Validation helpers for converting raw records into domain entities."""

from __future__ import annotations

from typing import Any, Iterable

from pydantic import ValidationError as PydanticValidationError

from aml_engine.core.exceptions import ValidationError
from aml_engine.entities.transaction import Transaction
from aml_engine.validation.schema import TransactionSchema


def validate_and_build(records: Iterable[dict[str, Any]]) -> list[Transaction]:
    """Validate raw records and return Transaction entities.

    Args:
        records: Iterable of raw transaction dictionaries.

    Returns:
        List of validated Transaction dataclass instances.

    Raises:
        ValidationError: If any record fails schema validation.
    """
    transactions: list[Transaction] = []
    for index, record in enumerate(records):
        try:
            payload = TransactionSchema.model_validate(record)
        except PydanticValidationError as exc:
            raise ValidationError(f"Invalid transaction record at index {index}: {exc}") from exc
        transactions.append(Transaction(**payload.model_dump()))
    return transactions
