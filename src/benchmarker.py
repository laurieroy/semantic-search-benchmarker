"""Retrieval benchmarking harness.

Benchmarks 4 configurations over the same evaluation dataset:

1. BM25 (Baseline)             — sparse index over fixed-256 chunks
2. Dense Vector (256 tokens)   — ChromaDB over fixed-256 chunks
3. Dense Vector (1024 tokens)  — ChromaDB over fixed-1024 chunks
4. Dense Vector (Structure)    — ChromaDB over structure-aware chunks

Metrics: Hit Rate@K, Recall@K, MRR@K, and p50/p95 query latency (ms).

Run with: ``uv run python -m src.benchmarker``
"""

from __future__ import annotations

import difflib
import json
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Literal

import numpy as np
from pydantic import BaseModel

from src.chunking import (
    DocumentChunk,
    FixedSizeChunker,
    StructureAwareChunker,
    header_events,
)
from src.indexer import BM25Index, DenseIndex, validate_config

CORPUS_DIR = Path("corpus")
EVAL_PATH = Path("data/eval_queries.json")
K_VALUES = (3, 5, 10)


class GroundTruthError(LookupError):
    """A ground-truth label could not be resolved to a corpus section."""


class QueryOutcome(BaseModel):
    """One query's outcome under one config: first relevant rank or ``None``.

    ``rank`` is the 1-based position of the first relevant hit within the
    returned top-``max_k`` list; ``None`` means the config missed entirely.
    ``kind`` is ``"bm25"`` or ``"dense"`` so UI failure analysis never has
    to parse the display ``config`` name.
    """

    query_id: str
    query: str
    query_type: str
    config: str
    kind: Literal["bm25", "dense"]
    rank: int | None
    n_relevant: int


class BenchmarkReport(BaseModel):
    """Aggregate metric rows plus per-query outcomes for failure analysis."""

    rows: list[dict]
    per_query: list[QueryOutcome]


def load_documents(corpus_dir: Path = CORPUS_DIR) -> dict[str, str]:
    """Load every Markdown file under ``corpus_dir`` (recursive)."""
    return {
        str(p): p.read_text(encoding="utf-8")
        for p in sorted(corpus_dir.rglob("*.md"))
    }


def load_eval_queries(path: Path = EVAL_PATH) -> list[dict]:
    """Load the labeled evaluation dataset."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _header_paths(text: str) -> list[tuple[int, int, list[str]]]:
    """``(line_index, level, full_header_path)`` for every real header."""
    paths: list[tuple[int, int, list[str]]] = []
    stack: list[tuple[int, str]] = []
    for line, level, title in header_events(text):
        stack = [(lvl, t) for lvl, t in stack if lvl < level]
        stack.append((level, title))
        paths.append((line, level, [t for _, t in stack]))
    return paths


def _section_span(text: str, header_path: list[str]) -> tuple[int, int] | None:
    """1-based [start, end] line span of the section named by ``header_path``.

    The section runs from its header line to the line before the next header
    of equal-or-higher rank (i.e., it includes all nested subsections).
    Returns ``None`` if the path is not found.
    """
    paths = _header_paths(text)
    match = next(((ln, lvl) for ln, lvl, p in paths if p == header_path), None)
    if match is None:
        return None
    target_line, target_level = match
    end = len(text.splitlines()) - 1
    for line, level, _ in paths:
        if line > target_line and level <= target_level:
            end = line - 1
            break
    return target_line + 1, end + 1


def _resolve_span(
    ground_truth: dict, docs: dict[str, str], label: str = ""
) -> tuple[int, int]:
    """Resolve ``doc`` + ``header_path`` to a line span or raise.

    An unresolvable label is a data bug, not a retrieval miss — fail loudly
    naming the query so stale eval data can never silently corrupt metrics.
    """
    where = f"{label}: " if label else ""
    doc = ground_truth["doc"]
    if doc not in docs:
        raise GroundTruthError(
            f"{where}doc {doc!r} not found in corpus" + _did_you_mean(doc, docs)
        )
    span = _section_span(docs[doc], ground_truth["header_path"])
    if span is None:
        known = [" > ".join(p) for _, _, p in _header_paths(docs[doc])]
        raise GroundTruthError(
            f"{where}header_path {ground_truth['header_path']!r} "
            f"not found in {doc!r}"
            + _did_you_mean(" > ".join(ground_truth["header_path"]), known)
        )
    return span


def _did_you_mean(target: str, candidates: Iterable[str]) -> str:
    """``"; did you mean: a | b"`` for the closest candidates, else ``""``."""
    close = difflib.get_close_matches(target, list(candidates), n=3, cutoff=0.6)
    return f"; did you mean: {' | '.join(close)}" if close else ""


def _validate_ground_truth(queries: list[dict], docs: dict[str, str]) -> None:
    """Resolve every label upfront — before chunking, indexing, or API calls.

    Collects all failures and raises once, so every stale label is fixed in
    a single pass rather than one run at a time.
    """
    errors: list[str] = []
    for q in queries:
        try:
            _resolve_span(q["ground_truth"], docs, label=q["id"])
        except GroundTruthError as e:
            errors.append(str(e))
    if errors:
        raise GroundTruthError(
            f"{len(errors)} unresolvable ground-truth label(s):\n  "
            + "\n  ".join(errors)
        )


def relevant_chunk_ids(
    ground_truth: dict, chunks: list[DocumentChunk], docs: dict[str, str]
) -> set[str]:
    """Chunk IDs covering the ground-truth section's line span.

    Ground truth is ``doc`` + ``header_path`` — never chunk indices — so
    relevance is computed per chunking strategy: a chunk is relevant iff it
    belongs to the doc and its line range intersects the section's span.
    Raises :class:`GroundTruthError` when the label cannot be resolved.
    """
    s, e = _resolve_span(ground_truth, docs)
    return {
        c.chunk_id
        for c in chunks
        if c.parent_doc == ground_truth["doc"]
        and c.metadata["start_line"] <= e
        and c.metadata["end_line"] >= s
    }


def hit_rate_at_k(ranked_hits: list[list[bool]], k: int) -> float:
    """Fraction of queries with at least one relevant item in top-K."""
    if not ranked_hits:
        return 0.0
    return sum(any(r[:k]) for r in ranked_hits) / len(ranked_hits)


def recall_at_k(ranked_hits: list[list[bool]], n_relevant: list[int], k: int) -> float:
    """Mean fraction of relevant items retrieved within top-K."""
    vals = [sum(r[:k]) / n for r, n in zip(ranked_hits, n_relevant) if n > 0]
    return sum(vals) / len(vals) if vals else 0.0


def mrr_at_k(ranked_hits: list[list[bool]], k: int) -> float:
    """Mean reciprocal rank of the first relevant item within top-K.

    A query with no relevant item in the top-K contributes 0.0.
    """
    total = 0.0
    for r in ranked_hits:
        for i, hit in enumerate(r[:k]):
            if hit:
                total += 1.0 / (i + 1)
                break
    return total / len(ranked_hits) if ranked_hits else 0.0


def _evaluate_config(
    name: str, kind: str, query_fn, queries: list[dict], chunks, docs, ks=K_VALUES
) -> tuple[list[dict], list[QueryOutcome]]:
    """Run all queries against one index; metric rows + per-query outcomes."""
    ranked_hits: list[list[bool]] = []
    n_relevant: list[int] = []
    latencies: list[float] = []
    outcomes: list[QueryOutcome] = []
    max_k = max(ks)
    for q in queries:
        rel = relevant_chunk_ids(q["ground_truth"], chunks, docs)
        t0 = time.perf_counter()
        hits = query_fn(q["query"], max_k)
        latencies.append((time.perf_counter() - t0) * 1000.0)
        flags = [c.chunk_id in rel for c, _ in hits]
        ranked_hits.append(flags)
        n_relevant.append(len(rel))
        outcomes.append(
            QueryOutcome(
                query_id=q["id"],
                query=q["query"],
                query_type=q.get("query_type", ""),
                config=name,
                kind=kind,
                rank=next((i + 1 for i, hit in enumerate(flags) if hit), None),
                n_relevant=len(rel),
            )
        )
    rows = []
    for k in ks:
        rows.append(
            {
                "config": name,
                "k": k,
                "hit_rate": hit_rate_at_k(ranked_hits, k),
                "recall": recall_at_k(ranked_hits, n_relevant, k),
                "mrr": mrr_at_k(ranked_hits, k),
                "p50_ms": float(np.percentile(latencies, 50)),
                "p95_ms": float(np.percentile(latencies, 95)),
            }
        )
    return rows, outcomes


def run_benchmark(
    ks=K_VALUES, on_progress: Callable[[str], None] | None = None
) -> BenchmarkReport:
    """Run all 4 configurations over the corpus and eval dataset."""
    validate_config()
    docs = load_documents()
    queries = load_eval_queries()
    _validate_ground_truth(queries, docs)

    configs = [
        ("BM25 (fixed-256)", "bm25", "bm25-fixed-256", FixedSizeChunker(256, 50)),
        ("Dense (fixed-256)", "dense", "dense-fixed-256", FixedSizeChunker(256, 50)),
        ("Dense (fixed-1024)", "dense", "dense-fixed-1024", FixedSizeChunker(1024, 100)),
        ("Dense (structure)", "dense", "dense-structure", StructureAwareChunker()),
    ]

    rows: list[dict] = []
    per_query: list[QueryOutcome] = []
    for name, kind, coll_name, chunker in configs:
        if on_progress is not None:
            on_progress(name)
        chunks = [
            c for doc, text in docs.items() for c in chunker.chunk(text, doc)
        ]
        if kind == "bm25":
            index = BM25Index()
            index.add(chunks)
        else:
            index = DenseIndex(collection_name=coll_name)
            index.add(chunks)
        config_rows, outcomes = _evaluate_config(
            name, kind, index.query, queries, chunks, docs, ks
        )
        rows.extend(config_rows)
        per_query.extend(outcomes)
    return BenchmarkReport(rows=rows, per_query=per_query)


def main() -> None:
    report = run_benchmark()
    header = f"{'config':<22} {'K':>3} {'hit':>6} {'recall':>7} {'mrr':>6} {'p50 ms':>9} {'p95 ms':>9}"
    print(header)
    print("-" * len(header))
    for r in report.rows:
        print(
            f"{r['config']:<22} {r['k']:>3} {r['hit_rate']:>6.2f} "
            f"{r['recall']:>7.2f} {r['mrr']:>6.2f} "
            f"{r['p50_ms']:>9.1f} {r['p95_ms']:>9.1f}"
        )


if __name__ == "__main__":
    main()
