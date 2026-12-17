"""Pydantic schemas for detection findings."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class FindingOut(BaseModel):
    """Detection finding response."""

    id: int
    rule_id: str
    transaction_id: Optional[str] = None
    entity_id: Optional[str] = None
    status: str
    evidence: dict[str, Any]
    triage_status: str = "NEW"
