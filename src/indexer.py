"""Dual indexing: dense vectors via ChromaDB + OpenAI, sparse via BM25.

* :class:`DenseIndex` embeds chunks with OpenAI ``text-embedding-3-small``,
  normalizes vectors to unit length, and stores them in a ChromaDB
  collection using cosine distance.
* :class:`BM25Index` builds an Okapi BM25 index over tokenized chunk text.

Both indexes share the :func:`tokenize` function so corpus documents and
queries are tokenized identically.
"""

from __future__ import annotations

import json
import os
import string
import uuid

import chromadb
import numpy as np
from dotenv import load_dotenv
from openai import OpenAI
from rank_bm25 import BM25Okapi

from src.chunking import DocumentChunk

load_dotenv()

DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"
_EMBED_BATCH = 256


class ConfigError(ValueError):
    """Invalid or missing environment configuration."""


def _embedding_model() -> str:
    """Resolved embedding model name — env-driven, read at call time."""
    return os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL).strip()


def validate_config() -> None:
    """Fail fast with named errors when required env vars are invalid."""
    if not (os.getenv("OPENAI_API_KEY") or "").strip():
        raise ConfigError(
            "OPENAI_API_KEY is not set — add it to .env (see .env.example)"
        )
    if not _embedding_model():
        raise ConfigError(
            "EMBEDDING_MODEL is set but empty — unset it to use the default"
        )

_SEPARATORS = string.punctuation.replace("_", "")
_PUNCT_TABLE = str.maketrans(_SEPARATORS, " " * len(_SEPARATORS))


def tokenize(text: str) -> list[str]:
    """Shared BM25 tokenizer: lowercase, punctuation→space, whitespace split.

    Punctuation becomes a separator rather than being deleted, so compound
    identifiers like ``server.maxRequestsPerSocket`` tokenize to their parts
    and a query for ``maxRequestsPerSocket`` can match. Underscore is kept,
    so snake_case identifiers like ``field_validator`` stay one exact token
    instead of dissolving into common words; leading/trailing underscores
    (Markdown ``_emphasis_``, dunders) are stripped. Used identically for
    corpus documents at ingestion and for queries at search time — never
    tokenize the two sides differently.
    """
    tokens = (t.strip("_") for t in text.lower().translate(_PUNCT_TABLE).split())
    return [t for t in tokens if t]


class DenseIndex:
    """ChromaDB-backed dense vector index over :class:`DocumentChunk`s."""

    def __init__(
        self,
        collection_name: str = "chunks",
        openai_client: OpenAI | None = None,
        chroma_client=None,
    ):
        self._openai = openai_client or OpenAI()
        self._chroma = chroma_client or chromadb.Client()
        # Ephemeral chromadb.Client()s share one in-process system, so a
        # same-named collection would leak chunks across instances (stale
        # docs, KeyError in query). Each index gets a private collection.
        self._collection = self._chroma.get_or_create_collection(
            f"{collection_name}-{uuid.uuid4().hex[:8]}",
            metadata={"hnsw:space": "cosine"},
        )
        self._chunks: dict[str, DocumentChunk] = {}

    def embed(self, texts: list[str]) -> np.ndarray:
        """Embed ``texts`` and normalize each vector to unit length."""
        vectors: list[list[float]] = []
        for i in range(0, len(texts), _EMBED_BATCH):
            resp = self._openai.embeddings.create(
                model=_embedding_model(), input=texts[i : i + _EMBED_BATCH]
            )
            vectors.extend(d.embedding for d in resp.data)
        arr = np.array(vectors, dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        return arr / np.maximum(norms, 1e-12)

    def add(self, chunks: list[DocumentChunk]) -> None:
        """Embed and store ``chunks`` in the collection."""
        if not chunks:
            return
        embeddings = self.embed([c.content for c in chunks])
        self._collection.add(
            ids=[c.chunk_id for c in chunks],
            embeddings=embeddings.tolist(),
            documents=[c.content for c in chunks],
            metadatas=[
                {
                    "parent_doc": c.parent_doc,
                    "start_line": c.metadata.get("start_line", 0),
                    "end_line": c.metadata.get("end_line", 0),
                    "header_path": json.dumps(c.metadata.get("header_path", [])),
                    "strategy": c.metadata.get("strategy", ""),
                    "n_tokens": c.metadata.get("n_tokens", 0),
                }
                for c in chunks
            ],
        )
        self._chunks.update({c.chunk_id: c for c in chunks})

    def query(
        self, query_text: str, k: int = 5
    ) -> list[tuple[DocumentChunk, float]]:
        """Return the top-``k`` chunks as ``(chunk, cosine_similarity)``."""
        qvec = self.embed([query_text])
        res = self._collection.query(query_embeddings=qvec.tolist(), n_results=k)
        return [
            (self._chunks[cid], 1.0 - dist)
            for cid, dist in zip(res["ids"][0], res["distances"][0])
        ]


class BM25Index:
    """Sparse lexical index using Okapi BM25."""

    def __init__(self):
        self._chunks: list[DocumentChunk] = []
        self._bm25: BM25Okapi | None = None

    def add(self, chunks: list[DocumentChunk]) -> None:
        """(Re)build the BM25 index over all chunks added so far."""
        self._chunks.extend(chunks)
        self._bm25 = BM25Okapi([tokenize(c.content) for c in self._chunks])

    def query(
        self, query_text: str, k: int = 5
    ) -> list[tuple[DocumentChunk, float]]:
        """Return the top-``k`` chunks as ``(chunk, bm25_score)``."""
        if self._bm25 is None:
            return []
        scores = self._bm25.get_scores(tokenize(query_text))
        # Stable descending sort: tied scores keep insertion order.
        top = np.argsort(-scores, kind="stable")[:k]
        # A zero score means no term overlap — return [] rather than K
        # arbitrary chunks masquerading as hits.
        return [(self._chunks[i], float(scores[i])) for i in top if scores[i] > 0]
