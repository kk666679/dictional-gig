from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from aml_engine.core.config import resolve_project_path
from aml_engine.rag.pipeline import RAGPipeline
from aml_engine.security.auth import require_role, require_user
from aml_engine.observability.agent_actions import log_agent_action

router = APIRouter(prefix="/rag", tags=["rag"])


class RAGIngestText(BaseModel):
    case_id: str = Field(..., min_length=1)
    source_name: str = Field(default="manual.txt", min_length=1)
    text: str = Field(..., min_length=1, max_length=200000)


class RAGQuery(BaseModel):
    case_id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1, max_length=10000)
    k: int = Field(default=5, ge=1, le=20)
    use_llm: bool | None = None


@router.post("/ingest/text")
def ingest_text(body: RAGIngestText, user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    pipeline = RAGPipeline()
    return pipeline.ingest_text(case_id=body.case_id, source_name=body.source_name, text=body.text)


@router.post("/ingest/file")
async def ingest_file(case_id: str, file: UploadFile = File(...), user: dict = Depends(require_role("admin", "compliance_officer", "analyst"))):
    suffix = Path(file.filename or "evidence.bin").suffix.lower()
    if suffix not in {".pdf", ".docx", ".html", ".htm", ".txt"}:
        raise HTTPException(status_code=400, detail="unsupported file type")
    data = await file.read()
    tmp_dir = resolve_project_path(Path("data") / "evidence_uploads")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / f"{case_id}_{Path(file.filename or 'evidence').name}"
    tmp_path.write_bytes(data)
    pipeline = RAGPipeline()
    return pipeline.ingest_file(case_id=case_id, path=tmp_path)


@router.post("/query")
def query(body: RAGQuery, user: dict = Depends(require_user)):
    pipeline = RAGPipeline()
    result = pipeline.answer(case_id=body.case_id, question=body.question, k=body.k, use_llm=body.use_llm)
    payload = result.to_dict()
    log_agent_action(
        agent_role="rag_api",
        tool_name="api.rag.query",
        status="ok",
        input_summary={"case_id": body.case_id, "question": body.question[:300], "k": body.k, "use_llm": body.use_llm},
        output_summary={"citation_count": len(payload.get("citations") or []), "retrieved_count": len(payload.get("retrieved") or [])},
        evidence_refs={"refs": (payload.get("citations") or [])[:20]},
        actor=str(user.get("sub") or user.get("username") or "api_user"),
        strict=False,
    )
    return payload


@router.get("/status")
def status(user: dict = Depends(require_user)):
    from aml_engine.core.config import get_config
    cfg = get_config()
    return {
        "enabled": cfg.rag.enabled,
        "embedding_provider": cfg.embedding.provider,
        "top_k": cfg.rag.top_k,
        "chunk_size": cfg.rag.chunk_size,
        "chunk_overlap": cfg.rag.chunk_overlap,
        "rerank_enabled": cfg.rag.rerank_enabled,
        "use_llm": cfg.rag.use_llm,
    }
