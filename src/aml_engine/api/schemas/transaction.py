"""Pydantic schemas for transaction endpoints."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TransactionCreate(BaseModel):
    """Payload for creating a transaction."""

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


class TransactionOut(TransactionCreate):
    """Transaction response model."""

    pass
