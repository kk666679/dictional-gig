"""Pydantic schemas for investigation cases."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class CaseOut(BaseModel):
    """Case response model."""

    case_id: str
    entity_id: str
    status: str
    notes: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class CaseNoteIn(BaseModel):
    """Payload for adding a case note."""

    note: str = Field(min_length=1, max_length=5000)


class CaseCloseIn(BaseModel):
    """Payload for closing a case."""

    decision: str = Field(min_length=1, max_length=128)
    reason: str = Field(default="", max_length=5000)
