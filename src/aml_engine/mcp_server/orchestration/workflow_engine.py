from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from aml_engine.database.models_advanced import WorkflowModel


class WorkflowEngine:
    def __init__(self, session) -> None:
        self.session = session

    def start(self, *, org_id: str, owner: str, workflow_type: str, state: dict) -> dict:
        workflow_id = str(uuid.uuid4())
        row = WorkflowModel(
            id=workflow_id,
            org_id=org_id,
            owner=owner,
            workflow_type=workflow_type,
            status="RUNNING",
            state=state or {},
            checkpoints=[{"step": "started", "timestamp": datetime.now(timezone.utc).isoformat()}],
        )
        self.session.add(row)
        self.session.flush()
        return self.serialize(row)

    def checkpoint(self, *, org_id: str, workflow_id: str, step: str, state: dict) -> dict:
        row = self.session.get(WorkflowModel, workflow_id)
        if not row or row.org_id != org_id:
            raise LookupError("workflow not found")
        checkpoints = list(row.checkpoints or [])
        checkpoints.append({"step": step, "timestamp": datetime.now(timezone.utc).isoformat()})
        row.checkpoints = checkpoints[-100:]
        row.state = state or {}
        row.status = "RUNNING"
        self.session.add(row)
        self.session.flush()
        return self.serialize(row)

    def complete(self, *, org_id: str, workflow_id: str, state: dict) -> dict:
        row = self.session.get(WorkflowModel, workflow_id)
        if not row or row.org_id != org_id:
            raise LookupError("workflow not found")
        row.status = "COMPLETED"
        row.state = state or {}
        row.checkpoints = list(row.checkpoints or [])[-100:] + [
            {"step": "completed", "timestamp": datetime.now(timezone.utc).isoformat()}
        ]
        self.session.add(row)
        self.session.flush()
        return self.serialize(row)

    def fail(self, *, org_id: str, workflow_id: str, error: str) -> dict:
        row = self.session.get(WorkflowModel, workflow_id)
        if not row or row.org_id != org_id:
            raise LookupError("workflow not found")
        row.status = "FAILED"
        row.last_error = error[:2000]
        row.checkpoints = list(row.checkpoints or [])[-100:] + [
            {"step": "failed", "timestamp": datetime.now(timezone.utc).isoformat()}
        ]
        self.session.add(row)
        self.session.flush()
        return self.serialize(row)

    def get(self, *, org_id: str, workflow_id: str) -> dict | None:
        row = self.session.get(WorkflowModel, workflow_id)
        return self.serialize(row) if row and row.org_id == org_id else None

    def list(self, *, org_id: str, status: str | None = None, limit: int = 50) -> list[dict]:
        stmt = select(WorkflowModel).where(WorkflowModel.org_id == org_id)
        if status:
            stmt = stmt.where(WorkflowModel.status == status.strip().upper())
        stmt = stmt.order_by(WorkflowModel.created_at.desc()).limit(max(1, min(limit, 200)))
        return [self.serialize(row) for row in self.session.scalars(stmt).all()]

    @staticmethod
    def serialize(row: WorkflowModel) -> dict:
        return {
            "id": row.id,
            "org_id": row.org_id,
            "workflow_type": row.workflow_type,
            "owner": row.owner,
            "status": row.status,
            "state": row.state or {},
            "checkpoints": row.checkpoints or [],
            "last_error": row.last_error,
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }
