"""Document extraction utilities for evidence ingestion."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    normalized = " ".join(text.split())
    if not normalized:
        return []
    if len(normalized) <= chunk_size:
        return [normalized]
    chunks: list[str] = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(normalized):
        chunks.append(normalized[start : start + chunk_size])
        start += step
    return chunks


def extract_text(path: str | Path) -> str:
    file_path = Path(path)
    suffix = file_path.suffix.lower()

    if suffix == ".pdf":
        try:
            import pdfplumber  # type: ignore
        except Exception as e:
            raise RuntimeError("pdfplumber is required for PDF extraction") from e
        parts: list[str] = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                parts.append(page.extract_text() or "")
        return "\n".join(parts)

    if suffix == ".docx":
        try:
            from docx import Document  # type: ignore
        except Exception as e:
            raise RuntimeError("python-docx is required for DOCX extraction") from e
        document = Document(str(file_path))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)

    if suffix in {".html", ".htm"}:
        try:
            from bs4 import BeautifulSoup  # type: ignore
        except Exception as e:
            raise RuntimeError("beautifulsoup4 is required for HTML extraction") from e
        soup = BeautifulSoup(file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
        return soup.get_text("\n")

    if suffix == ".txt":
        return file_path.read_text(encoding="utf-8", errors="ignore")

    raise ValueError(f"Unsupported document type: {suffix}")


def extract_document_chunks(path: str | Path, chunk_size: int = 500, overlap: int = 50) -> list[dict[str, Any]]:
    file_path = Path(path)
    text = extract_text(file_path)
    chunks = _chunk_text(text, chunk_size=chunk_size, overlap=overlap)
    return [
        {"source_name": file_path.name, "chunk_index": index, "content": chunk}
        for index, chunk in enumerate(chunks)
    ]
