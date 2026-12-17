from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select

from aml_engine.core.config import resolve_project_path
from aml_engine.database.connection import session_scope
from aml_engine.database.models import AuditLogModel, CaseEvidenceItemModel, InvestigationCaseModel
from aml_engine.ingestion.documents import extract_document_chunks
from aml_engine.retrieval.service import index_evidence, search_evidence, pgai_status
from aml_engine.security.auth import require_role, require_user

router = APIRouter(prefix="/evidence", tags=["evidence"])


class EvidenceNoteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    kind: str = Field(default="note", max_length=32)
    source: str = Field(default="analyst", max_length=64)
    linked_entity_ids: list[str] = Field(default_factory=list)


class EvidenceLinkUpdate(BaseModel):
    entity_id: str = Field(min_length=1, max_length=128)


def _serialize_item(row: CaseEvidenceItemModel) -> dict:
    return {
        "id": row.id,
        "case_id": row.case_id,
        "name": row.name,
        "kind": row.kind,
        "source": row.source,
        "storage_path": row.storage_path,
        "content_type": row.content_type,
        "linked_entity_ids": row.linked_entity_ids or [],
        "created_by": row.created_by,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def _ensure_case_exists(case_id: str) -> None:
    case = s_get = None
    # lightweight existence check; do not create implicit cases
    with session_scope() as s:
        case = s.get(InvestigationCaseModel, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="case not found")


@router.get("/{case_id}/items")
def list_case_evidence_items(case_id: str, user: dict = Depends(require_user)):
    _ensure_case_exists(case_id)
    with session_scope() as s:
        rows = s.scalars(
            select(CaseEvidenceItemModel)
            .where(CaseEvidenceItemModel.case_id == case_id)
            .order_by(CaseEvidenceItemModel.created_at.desc(), CaseEvidenceItemModel.id.desc())
        ).all()
        return [_serialize_item(r) for r in rows]


@router.post("/{case_id}/notes")
def create_evidence_note(
    case_id: str,
    body: EvidenceNoteCreate,
    user: dict = Depends(require_role("admin", "compliance_officer", "analyst")),
):
    _ensure_case_exists(case_id)
    kind = (body.kind or "note").strip().lower()
    if kind not in {"note", "document", "transaction", "screenshot"}:
        raise HTTPException(status_code=400, detail="unsupported evidence kind")
    with session_scope() as s:
        row = CaseEvidenceItemModel(
            case_id=case_id,
            name=body.name.strip(),
            kind=kind,
            source=(body.source or "analyst").strip() or "analyst",
            linked_entity_ids=[str(x) for x in (body.linked_entity_ids or []) if str(x).strip()],
            created_by=user.get("sub", "unknown"),
        )
        s.add(row)
        s.flush()
        s.add(
            AuditLogModel(
                case_id=case_id,
                actor=user.get("sub", "unknown"),
                action="EVIDENCE_NOTE_ADDED",
                detail={"evidence_id": row.id, "name": row.name, "kind": row.kind},
            )
        )
        s.flush()
        return _serialize_item(row)


@router.post("/{case_id}/items/{evidence_id}/link")
def link_evidence_item(
    case_id: str,
    evidence_id: int,
    body: EvidenceLinkUpdate,
    user: dict = Depends(require_role("admin", "compliance_officer", "analyst")),
):
    _ensure_case_exists(case_id)
    with session_scope() as s:
        row = s.get(CaseEvidenceItemModel, evidence_id)
        if not row or row.case_id != case_id:
            raise HTTPException(status_code=404, detail="evidence item not found")
        entity_id = body.entity_id.strip()
        links = [str(x) for x in (row.linked_entity_ids or []) if str(x).strip()]
        if entity_id not in links:
            links.append(entity_id)
            row.linked_entity_ids = links
            s.add(row)
            s.add(
                AuditLogModel(
                    case_id=case_id,
                    actor=user.get("sub", "unknown"),
                    action="EVIDENCE_LINKED",
                    detail={"evidence_id": row.id, "entity_id": entity_id, "name": row.name},
                )
            )
        s.flush()
        return _serialize_item(row)


@router.post("/{case_id}/upload")
async def upload_evidence(
    case_id: str,
    file: UploadFile = File(...),
    linked_entity_id: str | None = Form(default=None),
    user: dict = Depends(require_role("admin", "compliance_officer", "analyst")),
):
    _ensure_case_exists(case_id)
    suffix = Path(file.filename or "evidence.bin").suffix.lower()
    if suffix not in {".pdf", ".docx", ".html", ".htm", ".txt"}:
        raise HTTPException(status_code=400, detail="unsupported file type")
    data = await file.read()
    tmp_dir = resolve_project_path(Path("data") / "evidence_uploads")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename or "evidence").name
    tmp_path = tmp_dir / f"{case_id}_{safe_name}"
    tmp_path.write_bytes(data)

    chunks = []
    if suffix == ".txt":
        text_data = data.decode("utf-8", errors="ignore")
        chunks = [
            {"source_name": tmp_path.name, "chunk_index": i, "content": text_data[i : i + 500]}
            for i in range(0, max(1, len(text_data)), 450)
        ]
    else:
        chunks = extract_document_chunks(tmp_path)
    indexed = index_evidence(case_id=case_id, source_name=tmp_path.name, chunks=chunks)

    # optional S3 upload (best-effort)
    s3_info = {"status": "skipped"}
    try:
        from aml_engine.integrations.s3 import S3EvidenceStore

        store = S3EvidenceStore()
        s3_info = await store.put_bytes(data, key=f"cases/{case_id}/{tmp_path.name}")
    except Exception:
        pass

    item_payload = None
    with session_scope() as s:
        links = [linked_entity_id] if linked_entity_id and linked_entity_id.strip() else []
        row = CaseEvidenceItemModel(
            case_id=case_id,
            name=safe_name,
            kind="document",
            source="upload",
            storage_path=str(tmp_path),
            content_type=file.content_type,
            linked_entity_ids=links,
            created_by=user.get("sub", "unknown"),
        )
        s.add(row)
        s.flush()
        s.add(
            AuditLogModel(
                case_id=case_id,
                actor=user.get("sub", "unknown"),
                action="EVIDENCE_UPLOADED",
                detail={"evidence_id": row.id, "filename": safe_name, "chunks_indexed": indexed},
            )
        )
        s.flush()
        item_payload = _serialize_item(row)

    return {
        "case_id": case_id,
        "filename": safe_name,
        "chunks_indexed": indexed,
        "s3": s3_info,
        "item": item_payload,
    }


@router.get("/{case_id}/search")
def search_case_evidence(case_id: str, q: str = "", k: int = 5, user: dict = Depends(require_user)):
    _ensure_case_exists(case_id)
    if not q:
        return {"case_id": case_id, "query": q, "k": k, "results": []}
    results = search_evidence(case_id=case_id, query=q, k=k)
    return {"case_id": case_id, "query": q, "k": k, "results": results}


@router.get("/status/pgai")
def pgai_runtime_status(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    return pgai_status()


@router.get("/{evidence_id}")
def get_evidence_by_id(
    evidence_id: int,
    user: dict = Depends(require_user),
):
    with session_scope() as s:
        row = s.get(CaseEvidenceItemModel, evidence_id)
        if not row:
            raise HTTPException(status_code=404, detail="evidence not found")
        payload = _serialize_item(row)
        payload["authorized_download"] = bool(row.storage_path)
        return payload
