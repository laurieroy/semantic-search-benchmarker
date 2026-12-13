"""Unified search interface over the dense and sparse indices."""

from __future__ import annotations

from pydantic import BaseModel

from src.chunking import DocumentChunk
from src.indexer import BM25Index, DenseIndex


class SearchResult(BaseModel):
    """A standardized search hit, identical in shape across backends."""

    chunk_id: str
    content: str
    score: float
    rank: int
    source: str  # "dense" | "bm25"
    parent_doc: str
    metadata: dict


def _to_results(
    hits: list[tuple[DocumentChunk, float]], source: str
) -> list[SearchResult]:
    return [
        SearchResult(
            chunk_id=chunk.chunk_id,
            content=chunk.content,
            score=score,
            rank=i + 1,
            source=source,
            parent_doc=chunk.parent_doc,
            metadata=chunk.metadata,
        )
        for i, (chunk, score) in enumerate(hits)
    ]


class SearchEngine:
    """Query interface over a BM25 index and/or a dense vector index."""

    def __init__(
        self,
        dense_index: DenseIndex | None = None,
        bm25_index: BM25Index | None = None,
    ):
        self.dense = dense_index
        self.bm25 = bm25_index

    def search_dense(self, query: str, k: int = 5) -> list[SearchResult]:
        """Top-``k`` results by cosine similarity."""
        if self.dense is None:
            return []
        return _to_results(self.dense.query(query, k), "dense")

    def search_bm25(self, query: str, k: int = 5) -> list[SearchResult]:
        """Top-``k`` results by BM25 score."""
        if self.bm25 is None:
            return []
        return _to_results(self.bm25.query(query, k), "bm25")

    def search(self, query: str, k: int = 5) -> dict[str, list[SearchResult]]:
        """Run both backends and return ``{"dense": [...], "bm25": [...]}``."""
        return {
            "dense": self.search_dense(query, k),
            "bm25": self.search_bm25(query, k),
        }
