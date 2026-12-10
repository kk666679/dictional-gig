"""Base ingestion interfaces."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Iterable


class BaseLoader(ABC):
    """Abstract loader for transaction sources."""

    @abstractmethod
    def load(self, source: str | Path) -> list[dict[str, Any]]:
        """Load raw records from a source path.

        Args:
            source: Path to a CSV/JSON source file.

        Returns:
            List of raw record dictionaries.
        """
        raise NotImplementedError

    @staticmethod
    def _ensure_path(source: str | Path) -> Path:
        """Convert input to a path and validate existence."""
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"Source file not found: {path}")
        return path
