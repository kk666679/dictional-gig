from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select

from aml_engine.database.connection import session_scope
from aml_engine.ingestion.documents import extract_document_chunks
from aml_engine.retrieval.service import index_evidence, search_evidence, pgai_status
from aml_engine.security.auth import require_role, require_user

router = APIRouter(prefix="/evidence", tags=["evidence"])


@router.post("/{case_id}/upload")
async def upload_evidence(case_id: str, file: UploadFile = File(...), user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    suffix = Path(file.filename or "evidence.bin").suffix.lower()
    if suffix not in {'.pdf', '.docx', '.html', '.htm', '.txt'}:
        raise HTTPException(status_code=400, detail='unsupported file type')
    data = await file.read()
    tmp_dir = Path('data/evidence_uploads')
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / f"{case_id}_{Path(file.filename or 'evidence').name}"
    tmp_path.write_bytes(data)

    chunks = []
    if suffix == '.txt':
        text = data.decode('utf-8', errors='ignore')
        chunks = [{'source_name': tmp_path.name, 'chunk_index': i, 'content': text[i:i+500]} for i in range(0, max(1, len(text)), 450)]
    else:
        chunks = extract_document_chunks(tmp_path)
    indexed = index_evidence(case_id=case_id, source_name=tmp_path.name, chunks=chunks)

    # optional S3 upload (best-effort)
    s3_info = {'status': 'skipped'}
    try:
        from aml_engine.integrations.s3 import S3EvidenceStore
        store = S3EvidenceStore()
        s3_info = await store.put_bytes(data, key=f"cases/{case_id}/{tmp_path.name}")
    except Exception:
        pass

    return {'case_id': case_id, 'filename': tmp_path.name, 'chunks_indexed': indexed, 's3': s3_info}


@router.get("/{case_id}/search")
def search_case_evidence(case_id: str, q: str = "", k: int = 5, user: dict = Depends(require_user)):
    if not q:
        return {"case_id": case_id, "query": q, "k": k, "results": []}
    results = search_evidence(case_id=case_id, query=q, k=k)
    return {"case_id": case_id, "query": q, "k": k, "results": results}


@router.get("/status/pgai")
def pgai_runtime_status(user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    return pgai_status()
