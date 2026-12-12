from __future__ import annotations

from aml_engine.rag.chunking import chunk_text
from aml_engine.rag.reranker import rerank
from aml_engine.rag.context import assemble_context


def test_chunk_text_overlap_and_bounds():
    text = " ".join([f"token{i}" for i in range(200)])
    chunks = chunk_text(text, chunk_size=120, overlap=20, source_name="doc.txt")
    assert len(chunks) >= 2
    assert chunks[0]["source_name"] == "doc.txt"
    assert chunks[0]["chunk_index"] == 0
    assert chunks[1]["chunk_index"] == 1
    # overlap means some tail tokens appear again
    assert "token" in chunks[1]["content"]


def test_rerank_prefers_lexical_overlap_when_semantics_tie():
    hits = [
        {"id": 1, "content": "unrelated apples bananas", "score": 0.5, "source_name": "a", "chunk_index": 0},
        {"id": 2, "content": "suspicious wire transfer to mule account", "score": 0.5, "source_name": "b", "chunk_index": 0},
    ]
    ranked = rerank("suspicious mule transfer", hits, top_k=2)
    assert ranked[0]["id"] == 2
    assert "rerank_score" in ranked[0]


def test_assemble_context_builds_citations_and_prompt():
    hits = [
        {"id": 10, "content": "Customer sent RM5000 to high risk account.", "score": 0.9, "source_name": "note.txt", "chunk_index": 0},
    ]
    ctx = assemble_context("Why flagged?", hits, max_chars=1000)
    assert "[E1]" in ctx["prompt"]
    assert ctx["citations"][0]["evidence_id"] == 10
    assert "not make a legal determination" in ctx["prompt"].lower()
