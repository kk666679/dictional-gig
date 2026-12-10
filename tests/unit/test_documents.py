"""Unit tests for document extraction."""

from pathlib import Path

import pytest

from aml_engine.ingestion.documents import extract_text


def test_extract_html(tmp_path: Path) -> None:
    html = tmp_path / "sample.html"
    html.write_text("<html><body><h1>Hello</h1><p>AML evidence</p></body></html>", encoding="utf-8")
    text = extract_text(html)
    assert "Hello" in text
    assert "AML evidence" in text


def test_unsupported_extension(tmp_path: Path) -> None:
    bad = tmp_path / "sample.bin"
    bad.write_bytes(b"abc")
    with pytest.raises(ValueError):
        extract_text(bad)
