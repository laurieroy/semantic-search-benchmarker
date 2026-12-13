"""Tests for src.app pure helpers and the friendly-error UI path."""

from pathlib import Path

from src.app import classify_outcome, failure_rows, highlight_terms
from src.benchmarker import QueryOutcome

APP_PATH = Path(__file__).resolve().parent.parent / "src" / "app.py"


def test_highlight_marks_query_terms_case_insensitively():
    out = highlight_terms("See Field Validator usage.", "field validator")
    assert out == "See <mark>Field</mark> <mark>Validator</mark> usage."


def test_highlight_keeps_camel_case_identifier_whole():
    out = highlight_terms("Set maxRequestsPerSocket here.", "maxRequestsPerSocket")
    assert "<mark>maxRequestsPerSocket</mark>" in out


def test_highlight_does_not_mark_substrings():
    assert highlight_terms("jsonschema and json", "json") == (
        "jsonschema and <mark>json</mark>"
    )


def test_highlight_escapes_html_and_still_marks():
    out = highlight_terms("<script>x()</script> hook", "hook")
    assert "<script>" not in out
    assert "&lt;script&gt;" in out
    assert "<mark>hook</mark>" in out


def test_highlight_no_match_returns_escaped_text():
    assert highlight_terms("a <b> c", "zzz") == "a &lt;b&gt; c"
    assert highlight_terms("plain", "") == "plain"


def _outcome(qid, config, kind, rank, qtype="exact", n=1):
    return QueryOutcome(
        query_id=qid,
        query=f"query {qid}",
        query_type=qtype,
        config=config,
        kind=kind,
        rank=rank,
        n_relevant=n,
    )


def test_classify_outcome_labels_winners():
    assert classify_outcome(1, [3, None, 5]) == "BM25 wins"
    assert classify_outcome(None, [2, None, None]) == "Dense wins"
    assert classify_outcome(2, [1, 4]) == "Dense wins"
    assert classify_outcome(2, [2, None]) == "Tie"
    assert classify_outcome(None, [None]) == "Both miss"


def test_failure_rows_applies_k_cutoff():
    outcomes = [
        _outcome("q1", "BM25 (fixed-256)", "bm25", 4),
        _outcome("q1", "Dense (fixed-256)", "dense", 1),
        _outcome("q1", "Dense (fixed-1024)", "dense", None),
        _outcome("q1", "Dense (structure)", "dense", None),
        _outcome("q2", "BM25 (fixed-256)", "bm25", 1),
        _outcome("q2", "Dense (fixed-256)", "dense", None),
        _outcome("q2", "Dense (fixed-1024)", "dense", None),
        _outcome("q2", "Dense (structure)", "dense", None),
    ]
    rows = failure_rows(outcomes, k=3)
    assert len(rows) == 2
    # BM25 rank 4 is outside K=3 → miss → dense wins for q1.
    assert rows[0]["winner"] == "Dense wins"
    assert rows[0]["BM25 (fixed-256)"] is None
    assert rows[0]["Dense (fixed-256)"] == 1
    assert rows[1]["winner"] == "BM25 wins"
    assert rows[1]["BM25 (fixed-256)"] == 1


def test_app_shows_friendly_error_not_traceback(monkeypatch):
    from streamlit.testing.v1 import AppTest

    from src.indexer import ConfigError

    def _boom():
        raise ConfigError("OPENAI_API_KEY is not set — add it to .env")

    monkeypatch.setattr("src.indexer.validate_config", _boom)
    monkeypatch.setattr(
        "src.benchmarker.load_documents",
        lambda *a, **k: {"doc.md": "# A\nalpha body"},
    )
    at = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    assert not at.exception
    assert any("OPENAI_API_KEY" in w.value for w in at.warning)
