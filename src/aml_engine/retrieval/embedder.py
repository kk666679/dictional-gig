from __future__ import annotations

import hashlib
import math
from typing import Protocol

from aml_engine.core.config import get_config


class Embedder(Protocol):
    dim: int

    def embed(self, text: str) -> list[float]: ...


class DeterministicEmbedder:
    """Stable hash-based embedding for tests/demos (not semantically rich)."""

    def __init__(self, dim: int | None = None):
        cfg = get_config().embedding
        self.dim = int(dim or cfg.dim)

    def embed(self, text: str) -> list[float]:
        # expand sha256 digest deterministically to desired dim
        vals: list[float] = []
        seed = text.encode("utf-8", errors="ignore")
        counter = 0
        while len(vals) < self.dim:
            h = hashlib.sha256(seed + counter.to_bytes(4, "little")).digest()
            for i in range(0, len(h), 4):
                chunk = h[i : i + 4]
                if len(chunk) < 4:
                    break
                n = int.from_bytes(chunk, "little", signed=False)
                vals.append((n / 0xFFFFFFFF) * 2 - 1)
                if len(vals) >= self.dim:
                    break
            counter += 1
        # L2 normalize
        norm = math.sqrt(sum(v * v for v in vals)) or 1.0
        return [v / norm for v in vals]


class OpenAIEmbedder:
    def __init__(self, model: str | None = None, dim: int | None = None):
        cfg = get_config().embedding
        self.model = model or cfg.model or "text-embedding-3-small"
        self.dim = int(dim or cfg.dim)
        self._client = None

    def _client_obj(self):
        if self._client is None:
            from openai import OpenAI  # type: ignore

            self._client = OpenAI()
        return self._client

    def embed(self, text: str) -> list[float]:
        resp = self._client_obj().embeddings.create(model=self.model, input=text)
        return list(resp.data[0].embedding)


class SentenceTransformerEmbedder:
    def __init__(self, model: str | None = None):
        cfg = get_config().embedding
        model_name = model or cfg.model or "all-MiniLM-L6-v2"
        from sentence_transformers import SentenceTransformer  # type: ignore

        self._model = SentenceTransformer(model_name)
        self.dim = int(self._model.get_sentence_embedding_dimension())

    def embed(self, text: str) -> list[float]:
        vec = self._model.encode([text], normalize_embeddings=True)[0]
        return [float(x) for x in vec]


def get_embedder() -> Embedder:
    provider = get_config().embedding.provider.lower()
    if provider == "openai":
        return OpenAIEmbedder()
    if provider in ("sentence_transformers", "sentence-transformers", "st"):
        return SentenceTransformerEmbedder()
    if provider == "ollama":
        # Ollama uses OpenAI-compatible embeddings in some setups; keep deterministic unless configured.
        return DeterministicEmbedder()
    return DeterministicEmbedder()
