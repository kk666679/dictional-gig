from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from aml_engine.core.config import get_config
from aml_engine.ingestion.documents import extract_document_chunks, extract_text
from aml_engine.intelligence.llm_gateway import LLMGateway, LLMGatewayConfig
from aml_engine.rag.chunking import chunk_text
from aml_engine.rag.context import assemble_context
from aml_engine.rag.reranker import rerank
from aml_engine.retrieval.embedder import get_embedder
from aml_engine.retrieval.service import index_evidence, search_evidence
from aml_engine.security.pii import PIIScrubber
from aml_engine.harness.guardrails import GuardrailPolicy, enforce_guardrails
from aml_engine.agents.base import AgentResult


@dataclass
class RAGAnswer:
    question: str
    answer: str
    citations: list[dict[str, Any]] = field(default_factory=list)
    retrieved: list[dict[str, Any]] = field(default_factory=list)
    context_text: str = ""
    disclaimer: str = "Review-support output only; not a legal determination of guilt."

    def to_dict(self) -> dict[str, Any]:
        return {
            "question": self.question,
            "answer": self.answer,
            "citations": self.citations,
            "retrieved": self.retrieved,
            "context_text": self.context_text,
            "disclaimer": self.disclaimer,
        }


class RAGPipeline:
    """End-to-end RAG for case evidence: ingest -> chunk -> embed/index -> retrieve -> rerank -> answer."""

    def __init__(self, *, embedder=None, redact_pii: bool = True, llm_gateway: LLMGateway | None = None):
        self.embedder = embedder or get_embedder()
        self.redact_pii = redact_pii
        self._scrubber = PIIScrubber(enabled=redact_pii, use_presidio=True)
        self.llm_gateway = llm_gateway

    def _gateway(self) -> LLMGateway:
        if self.llm_gateway is not None:
            return self.llm_gateway
        cfg = get_config()
        llm = cfg.llm
        return LLMGateway(LLMGatewayConfig(
            enabled=llm.enabled,
            provider=llm.provider,
            model=llm.model,
            timeout_seconds=llm.timeout_seconds,
            max_tokens=llm.max_tokens,
            redact_pii=llm.redact_pii,
            block_on_pii=llm.block_on_pii,
            allow_provider_fallback=llm.allow_provider_fallback,
            allowed_providers=getattr(llm, "allowed_providers", None) or ["deterministic", "litellm", "openai", "project_ai_gateway"],
            api_base=getattr(llm, "api_base", "") or "",
            api_key_env=getattr(llm, "api_key_env", "") or "",
            gateway_user=getattr(llm, "gateway_user", "") or "",
            gateway_tags=list(getattr(llm, "gateway_tags", []) or []),
        ))

    def _sanitize(self, text: str) -> str:
        if not self.redact_pii:
            return text
        return self._scrubber.redact(text).redacted_text

    def ingest_text(self, *, case_id: str, source_name: str, text: str) -> dict[str, Any]:
        clean = self._sanitize(text)
        cfg = get_config().rag
        chunks = chunk_text(clean, source_name=source_name, chunk_size=cfg.chunk_size, overlap=cfg.chunk_overlap)
        indexed = index_evidence(case_id=case_id, source_name=source_name, chunks=chunks, embedder=self.embedder, redact_pii=False)
        return {"case_id": case_id, "source_name": source_name, "chunks_indexed": indexed}

    def ingest_file(self, *, case_id: str, path: str | Path) -> dict[str, Any]:
        p = Path(path)
        suffix = p.suffix.lower()
        if suffix == ".txt":
            text = p.read_text(encoding="utf-8", errors="ignore")
            return self.ingest_text(case_id=case_id, source_name=p.name, text=text)
        chunks = extract_document_chunks(p)
        if self.redact_pii:
            for c in chunks:
                c["content"] = self._sanitize(str(c.get("content", "")))
        indexed = index_evidence(case_id=case_id, source_name=p.name, chunks=chunks, embedder=self.embedder, redact_pii=False)
        return {"case_id": case_id, "source_name": p.name, "chunks_indexed": indexed}

    def retrieve(self, *, case_id: str, query: str, k: int = 5) -> list[dict[str, Any]]:
        cfg = get_config().rag
        kk = k or cfg.top_k
        hits = search_evidence(case_id=case_id, query=query, k=max(kk, 5), embedder=self.embedder)
        if cfg.rerank_enabled:
            return rerank(query, hits, top_k=kk)
        return hits[: max(1, kk)]

    def answer(self, *, case_id: str, question: str, k: int = 5, use_llm: bool | None = None) -> RAGAnswer:
        hits = self.retrieve(case_id=case_id, query=question, k=k)
        if not hits:
            return RAGAnswer(
                question=question,
                answer="No indexed evidence was found for this case/question. Upload case documents or ingest evidence before asking RAG questions.",
                citations=[],
                retrieved=[],
            )
        cfg = get_config()
        ctx = assemble_context(question, hits, max_chars=cfg.rag.max_context_chars)
        should_use_llm = (cfg.llm.enabled and cfg.rag.use_llm) if use_llm is None else use_llm

        # Guardrail pre-check on retrieved content (prompt-injection / tipping-off cues in evidence).
        evidence_text = "\n".join(str(h.get("content", ""))[:500] for h in hits[:k])
        evidence_guard = enforce_guardrails(
            AgentResult(agent="rag_pipeline", ok=True, summary=evidence_text, data={}),
            GuardrailPolicy(),
        )
        evidence_warnings = list(evidence_guard.warnings)
        # also block if raw retrieved evidence contains obvious injection/tipping-off patterns
        from aml_engine.harness.guardrails import check_prompt_injection, check_tipping_off, check_guilt_assertions
        if check_prompt_injection(evidence_text):
            evidence_warnings.append("guardrail_prompt_injection:retrieved_evidence")
        if check_tipping_off(evidence_text):
            evidence_warnings.append("guardrail_tipping_off:retrieved_evidence")
        if check_guilt_assertions(evidence_text):
            evidence_warnings.append("guardrail_guilt_assertion:retrieved_evidence")
        answer_text = None
        if should_use_llm:
            res = self._gateway().complete(ctx["prompt"], system=cfg.llm.system_prompt)
            if res.ok and res.content:
                answer_text = res.content.strip()
        if not answer_text:
            lines = []
            for i, h in enumerate(hits[:k], start=1):
                snippet = str(h.get("content", "")).strip().replace("\n", " ")
                lines.append(f"[E{i}] ({h.get('source_name')}#{h.get('chunk_index')}, score={h.get('score')}): {snippet[:320]}")
            answer_text = (
                "Evidence-grounded summary (review required):\n"
                + "\n".join(lines)
                + "\n\nLimitations: This response is based only on retrieved case evidence and may be incomplete."
            )
        # Final guardrail pass (tipping-off/guilt/prompt-injection/PII leakage cues).
        gr = enforce_guardrails(AgentResult(agent="rag_pipeline", ok=True, summary=answer_text, data={"citations": ctx["citations"]}), GuardrailPolicy())
        if evidence_warnings:
            gr.warnings.extend(evidence_warnings)
            # evidence-side injection/tipping-off signals force safe response
            if any('tipping_off' in w or 'prompt_injection' in w or 'guilt_assertion' in w for w in evidence_warnings):
                gr.ok = False
                gr.summary = "[BLOCKED: retrieved evidence failed safety guardrails] Evidence requires human review before use."
        safe_answer = gr.summary if not gr.ok else answer_text
        disclaimer = gr.disclaimer
        return RAGAnswer(
            question=question,
            answer=safe_answer,
            citations=ctx["citations"],
            retrieved=hits,
            context_text=ctx["context_text"],
            disclaimer=disclaimer,
        )
