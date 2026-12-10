"""Document extraction utilities for evidence ingestion."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup
from docx import Document
import pdfplumber


def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping chunks.

    Args:
        text: Source text.
        chunk_size: Maximum characters per chunk.
        overlap: Number of overlapping characters between chunks.

    Returns:
        List of text chunks.
    """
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
    """Extract plain text from PDF, DOCX, or HTML files.

    Args:
        path: Path to a supported document.

    Returns:
        Extracted plain text.

    Raises:
        ValueError: If the file type is unsupported.
    """
    file_path = Path(path)
    suffix = file_path.suffix.lower()

    if suffix == ".pdf":
        parts: list[str] = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                parts.append(page.extract_text() or "")
        return "\n".join(parts)

    if suffix == ".docx":
        document = Document(str(file_path))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)

    if suffix in {".html", ".htm"}:
        soup = BeautifulSoup(file_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
        return soup.get_text("\n")

    raise ValueError(f"Unsupported document type: {suffix}")


def extract_document_chunks(path: str | Path, chunk_size: int = 500, overlap: int = 50) -> list[dict[str, Any]]:
    """Extract and chunk a document into evidence-ready records.

    Args:
        path: Document path.
        chunk_size: Maximum chunk size.
        overlap: Chunk overlap.

    Returns:
        List of chunk dictionaries with source metadata.
    """
    file_path = Path(path)
    text = extract_text(file_path)
    chunks = _chunk_text(text, chunk_size=chunk_size, overlap=overlap)
    return [
        {
            "source_name": file_path.name,
            "chunk_index": index,
            "content": chunk,
        }
        for index, chunk in enumerate(chunks)
    ]
