"""E-wallet transaction loader."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from aml_engine.ingestion.base import BaseLoader


class EWalletLoader(BaseLoader):
    """Load e-wallet transaction records from CSV or JSON."""

    def load(self, source: str | Path) -> list[dict[str, Any]]:
        """Load e-wallet records.

        Args:
            source: CSV or JSON file path.

        Returns:
            Raw record dictionaries.
        """
        path = self._ensure_path(source)
        if path.suffix.lower() == ".json":
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                raise ValueError("E-wallet JSON source must contain a list of records")
            return [dict(row) for row in data]

        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            return [dict(row) for row in reader]
