from __future__ import annotations

import hashlib
import math
import os
from typing import Protocol


class Embedder(Protocol):
    dim: int
    def embed(self, text: str) -> list[float]: ...


class DeterministicEmbedder:
    """Stable hash-based embedding for tests/demos (not semantically rich)."""

    def __init__(self, dim: int | None = None):
        self.dim = int(dim or os.getenv('AML_EMBEDDING_DIM', '384'))

    def embed(self, text: str) -> list[float]:
        # expand sha256 digest deterministically to desired dim
        vals: list[float] = []
        seed = text.encode('utf-8', errors='ignore')
        counter = 0
        while len(vals) < self.dim:
            h = hashlib.sha256(seed + counter.to_bytes(4, 'little')).digest()
            for i in range(0, len(h), 4):
                chunk = h[i:i+4]
                if len(chunk) < 4:
                    break
                n = int.from_bytes(chunk, 'little', signed=False)
                vals.append((n / 0xFFFFFFFF) * 2 - 1)
                if len(vals) >= self.dim:
                    break
            counter += 1
        # L2 normalize
        norm = math.sqrt(sum(v*v for v in vals)) or 1.0
        return [v / norm for v in vals]


class OpenAIEmbedder:
    def __init__(self, model: str = 'text-embedding-3-small', dim: int | None = None):
        self.model = model
        self.dim = int(dim or os.getenv('AML_EMBEDDING_DIM', '384'))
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
    def __init__(self, model: str = 'all-MiniLM-L6-v2'):
        from sentence_transformers import SentenceTransformer  # type: ignore
        self._model = SentenceTransformer(model)
        self.dim = int(self._model.get_sentence_embedding_dimension())

    def embed(self, text: str) -> list[float]:
        vec = self._model.encode([text], normalize_embeddings=True)[0]
        return [float(x) for x in vec]


def get_embedder() -> Embedder:
    provider = os.getenv('AML_EMBEDDING_PROVIDER', 'deterministic').lower()
    if provider == 'openai':
        return OpenAIEmbedder()
    if provider in ('sentence_transformers', 'sentence-transformers', 'st'):
        return SentenceTransformerEmbedder()
    if provider == 'ollama':
        # Ollama uses OpenAI-compatible embeddings in some setups; keep deterministic unless configured.
        return DeterministicEmbedder()
    return DeterministicEmbedder()
