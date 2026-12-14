"""RAG pipeline components for AML case evidence."""

__all__ = ["RAGPipeline", "RAGAnswer", "chunk_text"]


def __getattr__(name: str):
    if name in ("RAGPipeline", "RAGAnswer"):
        from aml_engine.rag.pipeline import RAGAnswer, RAGPipeline

        return {"RAGPipeline": RAGPipeline, "RAGAnswer": RAGAnswer}[name]
    if name == "chunk_text":
        from aml_engine.rag.chunking import chunk_text

        return chunk_text
    raise AttributeError(name)
