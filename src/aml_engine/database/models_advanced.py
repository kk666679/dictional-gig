from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from aml_engine.database.models import Base


class MuleIndicatorModel(Base):
    __tablename__ = "mule_indicators"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[str] = mapped_column(String(64), index=True)
    fan_in: Mapped[int] = mapped_column(Integer, default=0)
    fan_out: Mapped[int] = mapped_column(Integer, default=0)
    avg_hold_hours: Mapped[float] = mapped_column(Float, default=0.0)
    txn_count_24h: Mapped[int] = mapped_column(Integer, default=0)
    round_amount_ratio: Mapped[float] = mapped_column(Float, default=0.0)
    mule_score: Mapped[float] = mapped_column(Float, default=0.0)
    computed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class StructuringEventModel(Base):
    __tablename__ = "structuring_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[str] = mapped_column(String(64), index=True)
    threshold: Mapped[float] = mapped_column(Numeric(18, 2))
    txn_count: Mapped[int] = mapped_column(Integer)
    aggregate: Mapped[float] = mapped_column(Numeric(18, 2))
    window_start: Mapped[datetime] = mapped_column(DateTime)
    window_end: Mapped[datetime] = mapped_column(DateTime)
    evidence: Mapped[str] = mapped_column(Text, default="{}")


class STRFilingModel(Base):
    __tablename__ = "str_filings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[str] = mapped_column(String(64), index=True)
    filed_by: Mapped[str] = mapped_column(String(128))
    filed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    regulator_ref: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    narrative: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="DRAFT")   # DRAFT|FILED|ACKNOWLEDGED|UNDER_INVESTIGATION|PROSECUTED|CLOSED_NO_ACTION
    outcome: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    outcome_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    outcome_notes: Mapped[str] = mapped_column(Text, default="")
    jurisdiction: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    predicate_references: Mapped[list] = mapped_column(JSON, default=list)
    evidence_ids: Mapped[list] = mapped_column(JSON, default=list)


class EDDActionModel(Base):
    __tablename__ = "edd_actions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(32))  # RESTRICT|BLOCK|CLOSE|LIFT
    reason: Mapped[str] = mapped_column(Text)
    requested_by: Mapped[str] = mapped_column(String(128))
    approved_by: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING")  # PENDING|APPROVED|REJECTED|EXECUTED
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    effective_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class IntelligenceEntryModel(Base):
    __tablename__ = "intelligence_entries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    source: Mapped[str] = mapped_column(String(64))
    category: Mapped[str] = mapped_column(String(64))  # ADVERSE_MEDIA|REGULATOR|INDUSTRY|SANCTIONS
    title: Mapped[str] = mapped_column(String(255))
    detail: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[str] = mapped_column(String(16), default="MEDIUM")
    external_ref: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ComplianceTransitionModel(Base):
    __tablename__ = "compliance_stage_transitions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    org_id: Mapped[str] = mapped_column(String(64), default="default", index=True)
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    previous_stage: Mapped[str] = mapped_column(String(32))
    new_stage: Mapped[str] = mapped_column(String(32), index=True)
    rationale: Mapped[str] = mapped_column(Text)
    evidence_ids: Mapped[list] = mapped_column(JSON, default=list)
    corroboration_reference: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    str_reference: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    case_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    legal_or_policy_basis: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    actor: Mapped[str] = mapped_column(String(128))
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ScreeningHitModel(Base):
    __tablename__ = "screening_hits"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    org_id: Mapped[str] = mapped_column(String(64), default="default", index=True)
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    category: Mapped[str] = mapped_column(String(32), index=True)
    source: Mapped[str] = mapped_column(String(128))
    match_name: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32), default="OPEN")
    cleared_by: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    cleared_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    clearance_rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    supporting_evidence_ids: Mapped[list] = mapped_column(JSON, default=list)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    received_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class SourceOfFundsModel(Base):
    __tablename__ = "source_of_funds"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    org_id: Mapped[str] = mapped_column(String(64), default="default", index=True)
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    verification_status: Mapped[str] = mapped_column(String(32), default="UNVERIFIED")
    explanation: Mapped[str] = mapped_column(Text, default="")
    evidence_ids: Mapped[list] = mapped_column(JSON, default=list)
    verified_by: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class DeviceLinkageModel(Base):
    __tablename__ = "device_linkages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    org_id: Mapped[str] = mapped_column(String(64), default="default", index=True)
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    device_fingerprint: Mapped[str] = mapped_column(String(255))
    link_type: Mapped[str] = mapped_column(String(32), default="SHARED_DEVICE")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_ids: Mapped[list] = mapped_column(JSON, default=list)
    observed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class WorkflowModel(Base):
    __tablename__ = "mcp_workflows"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    org_id: Mapped[str] = mapped_column(String(64), default="default", index=True)
    workflow_type: Mapped[str] = mapped_column(String(64), index=True)
    owner: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(32), default="RUNNING", index=True)
    state: Mapped[dict] = mapped_column(JSON, default=dict)
    checkpoints: Mapped[list] = mapped_column(JSON, default=list)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class GovernanceDecisionModel(Base):
    __tablename__ = "governance_decisions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    org_id: Mapped[str] = mapped_column(String(64), default="default", index=True)
    subject_type: Mapped[str] = mapped_column(String(32), index=True)
    subject_id: Mapped[str] = mapped_column(String(128), index=True)
    proposed_action: Mapped[str] = mapped_column(String(255))
    rationale: Mapped[str] = mapped_column(Text)
    evidence_ids: Mapped[list] = mapped_column(JSON, default=list)
    policy_version: Mapped[str] = mapped_column(String(64), default="v1")
    model_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    requested_by: Mapped[str] = mapped_column(String(128))
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    review_rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class EvidenceLineageModel(Base):
    __tablename__ = "evidence_lineage"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    org_id: Mapped[str] = mapped_column(String(64), default="default", index=True)
    decision_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    result_type: Mapped[str] = mapped_column(String(64), index=True)
    result_id: Mapped[str] = mapped_column(String(128), index=True)
    source_type: Mapped[str] = mapped_column(String(64))
    source_id: Mapped[str] = mapped_column(String(128))
    source_timestamp: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    transformation: Mapped[str] = mapped_column(String(255), default="direct")
    policy_version: Mapped[str] = mapped_column(String(64), default="v1")
    model_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
