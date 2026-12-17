"""Validation schemas for transaction ingestion."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TransactionSchema(BaseModel):
    """Strict schema for inbound transaction records."""

    model_config = ConfigDict(str_strip_whitespace=True)

    transaction_id: str = Field(min_length=1, max_length=64)
    source_account: str = Field(min_length=1, max_length=64)
    destination_account: str = Field(min_length=1, max_length=64)
    amount: Decimal = Field(gt=0)
    currency: str = Field(min_length=3, max_length=8)
    transaction_time: datetime
    payment_channel: str = Field(min_length=1, max_length=64)
    transaction_reference: Optional[str] = Field(default=None, max_length=128)
    merchant_id: Optional[str] = Field(default=None, max_length=64)
    transaction_purpose: Optional[str] = Field(default=None, max_length=128)

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        """Validate currency is a simple ISO-like uppercase code."""
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise ValueError("currency must be a 3-letter ISO code")
        return cleaned

    @field_validator("transaction_time")
    @classmethod
    def validate_timezone(cls, value: datetime) -> datetime:
        """Require timezone-aware timestamps for deterministic comparisons."""
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("transaction_time must be timezone-aware")
        return value
