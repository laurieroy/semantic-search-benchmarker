"""Metric math and ground-truth resolution tests — deterministic, no I/O."""

import pytest

from src.benchmarker import (
    hit_rate_at_k,
    mrr_at_k,
    recall_at_k,
    relevant_chunk_ids,
)
from src.chunking import StructureAwareChunker


def test_hit_rate_at_k():
    ranked = [
        [True, False, False],
        [False, True, False],
        [False, False, False],
    ]
    assert hit_rate_at_k(ranked, 1) == pytest.approx(1 / 3)
    assert hit_rate_at_k(ranked, 3) == pytest.approx(2 / 3)
    assert hit_rate_at_k([], 5) == 0.0


def test_mrr_at_k():
    ranked = [[True, False], [False, True], [False, False]]
    assert mrr_at_k(ranked, 2) == pytest.approx(0.5)
    assert mrr_at_k(ranked, 1) == pytest.approx(1 / 3)
    # A relevant item outside top-K earns zero credit.
    assert mrr_at_k([[False, False, True]], 2) == 0.0
    assert mrr_at_k([], 5) == 0.0


def test_metrics_with_multiple_relevant_in_top_k():
    # Several relevant items in top-K: hit counts once, MRR uses the first.
    ranked = [[True, True, False], [False, True, True]]
    assert hit_rate_at_k(ranked, 3) == 1.0
    assert mrr_at_k(ranked, 3) == pytest.approx((1.0 + 0.5) / 2)
    assert recall_at_k(ranked, [2, 3], 3) == pytest.approx((1.0 + 2 / 3) / 2)


def test_recall_at_k():
    ranked = [[True, False], [False, True]]
    assert recall_at_k(ranked, [2, 1], 2) == pytest.approx(0.75)
    # Queries with no known-relevant items are dropped from the mean.
    assert recall_at_k(ranked, [0, 0], 2) == 0.0
    assert recall_at_k([], [], 5) == 0.0


_DOC = """\
# Alpha

alpha body

## Beta

beta body line a
beta body line b

# Gamma

gamma body
"""


def _docs():
    return {"doc.md": _DOC}


def test_relevant_chunk_ids_maps_header_span():
    docs = _docs()
    chunks = StructureAwareChunker().chunk(_DOC, "doc.md")
    gt = {"doc": "doc.md", "header_path": ["Alpha", "Beta"]}
    beta = next(
        c for c in chunks if c.metadata["header_path"][-1] == "Beta"
    )
    assert relevant_chunk_ids(gt, chunks, docs) == {beta.chunk_id}


def test_relevant_chunk_ids_doc_scoped():
    # A header_path valid in one doc must not match a same-named header
    # in another doc.
    docs = {"doc.md": _DOC, "other.md": _DOC}
    chunks = StructureAwareChunker().chunk(_DOC, "other.md")
    gt = {"doc": "doc.md", "header_path": ["Alpha", "Beta"]}
    assert relevant_chunk_ids(gt, chunks, docs) == set()


def test_run_benchmark_rejects_bad_label_before_any_indexing(monkeypatch):
    import src.benchmarker as bm

    def _no_index(*args, **kwargs):
        raise AssertionError("index built before ground truth was validated")

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(bm, "load_documents", _docs)
    monkeypatch.setattr(
        bm,
        "load_eval_queries",
        lambda: [
            {
                "id": "q-bad",
                "query": "anything",
                "ground_truth": {"doc": "doc.md", "header_path": ["Nope"]},
            }
        ],
    )
    monkeypatch.setattr(bm, "BM25Index", _no_index)
    monkeypatch.setattr(bm, "DenseIndex", _no_index)
    with pytest.raises(bm.GroundTruthError, match="q-bad"):
        bm.run_benchmark()


def test_run_benchmark_reports_per_query_ranks(monkeypatch):
    import src.benchmarker as bm

    class _FakeIndex:
        """Content-substring search: deterministic hits, no embedding calls."""

        def __init__(self, *args, **kwargs):
            self._chunks = []

        def add(self, chunks):
            self._chunks = list(chunks)

        def query(self, q, k):
            return [(c, 1.0) for c in self._chunks if q in c.content][:k]

    queries = [
        {
            "id": "q-all",
            "query": "body",
            "query_type": "exact",
            "ground_truth": {"doc": "doc.md", "header_path": ["Alpha", "Beta"]},
        },
        {
            "id": "q-gamma",
            "query": "gamma",
            "query_type": "conceptual",
            "ground_truth": {"doc": "doc.md", "header_path": ["Gamma"]},
        },
        {
            "id": "q-miss",
            "query": "zzq",
            "query_type": "conceptual",
            "ground_truth": {"doc": "doc.md", "header_path": ["Alpha"]},
        },
    ]
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(bm, "load_documents", _docs)
    monkeypatch.setattr(bm, "load_eval_queries", lambda: queries)
    monkeypatch.setattr(bm, "BM25Index", _FakeIndex)
    monkeypatch.setattr(bm, "DenseIndex", _FakeIndex)

    report = bm.run_benchmark()

    assert len(report.rows) == 12  # 4 configs × 3 K values
    assert len(report.per_query) == 12  # 4 configs × 3 queries
    ranks = {(o.query_id, o.config): o.rank for o in report.per_query}
    # "body" appears in all 3 structure-aware sections; Beta is rank 2.
    assert ranks[("q-all", "Dense (structure)")] == 2
    # Fixed chunkers emit one whole-doc chunk over this tiny doc → rank 1.
    assert ranks[("q-all", "BM25 (fixed-256)")] == 1
    assert ranks[("q-gamma", "Dense (structure)")] == 1
    assert ranks[("q-miss", "Dense (structure)")] is None
    kinds = {o.config: o.kind for o in report.per_query}
    assert kinds["BM25 (fixed-256)"] == "bm25"
    assert kinds["Dense (structure)"] == "dense"
    q_all = next(o for o in report.per_query if o.query_id == "q-all")
    assert q_all.query_type == "exact"
    assert q_all.n_relevant >= 1


def test_validate_ground_truth_reports_every_bad_label_at_once():
    from src.benchmarker import GroundTruthError, _validate_ground_truth

    queries = [
        {"id": "q-ok", "ground_truth": {"doc": "doc.md", "header_path": ["Alpha"]}},
        {"id": "q-bad1", "ground_truth": {"doc": "doc.md", "header_path": ["Nope"]}},
        {"id": "q-bad2", "ground_truth": {"doc": "gone.md", "header_path": ["Alpha"]}},
    ]
    with pytest.raises(GroundTruthError) as exc:
        _validate_ground_truth(queries, _docs())
    msg = str(exc.value)
    assert "2 unresolvable" in msg
    assert "q-bad1" in msg and "q-bad2" in msg
    assert "q-ok" not in msg


def test_unresolvable_ground_truth_suggests_closest_match():
    from src.benchmarker import GroundTruthError

    docs = _docs()
    chunks = StructureAwareChunker().chunk(_DOC, "doc.md")
    with pytest.raises(GroundTruthError, match="did you mean.*Alpha > Beta"):
        relevant_chunk_ids(
            {"doc": "doc.md", "header_path": ["Alpha", "Bta"]}, chunks, docs
        )
    with pytest.raises(GroundTruthError, match="did you mean.*doc.md"):
        relevant_chunk_ids(
            {"doc": "dc.md", "header_path": ["Alpha"]}, chunks, docs
        )


def test_unresolvable_ground_truth_raises():
    from src.benchmarker import GroundTruthError

    docs = _docs()
    chunks = StructureAwareChunker().chunk(_DOC, "doc.md")
    with pytest.raises(GroundTruthError, match="Nope"):
        relevant_chunk_ids(
            {"doc": "doc.md", "header_path": ["Nope"]}, chunks, docs
        )
    with pytest.raises(GroundTruthError, match="missing.md"):
        relevant_chunk_ids(
            {"doc": "missing.md", "header_path": ["Alpha"]}, chunks, docs
        )
