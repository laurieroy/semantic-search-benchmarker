"""SearchWorkbench — live BM25-vs-Dense comparator and benchmark dashboard.

Two modes (Streamlit tabs):

* **Live Search Comparator** — side-by-side top-K results from BM25 and
  dense vector search over the same user-selected chunking strategy, with
  score readouts, per-search latency, and highlighted matching terms.
* **Benchmark Dashboard** — "Run Benchmark" executes the 4-config
  evaluation suite over ``data/eval_queries.json``; metric table, bar
  charts, and a failure-analysis panel showing which engine won per query.

Run from the repo root: ``uv run streamlit run src/app.py``
"""

from __future__ import annotations

import html
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
import streamlit as st

# Streamlit Cloud puts the script's dir (src/) on sys.path, not the repo
# root — `from src.*` only resolves if the root is inserted first.
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.benchmarker import (
    GroundTruthError,
    QueryOutcome,
    load_documents,
    run_benchmark,
)
from src.chunking import FixedSizeChunker, StructureAwareChunker
from src.indexer import (
    BM25Index,
    ConfigError,
    DenseIndex,
    tokenize,
    validate_config,
)
from src.search import SearchEngine, SearchResult

STRATEGIES = {
    "Fixed 256 tokens": ("fixed-256", lambda: FixedSizeChunker(256, 50)),
    "Fixed 1024 tokens": ("fixed-1024", lambda: FixedSizeChunker(1024, 100)),
    "Structure-aware": ("structure", StructureAwareChunker),
}
_SNIPPET_CHARS = 1500


def highlight_terms(text: str, query: str) -> str:
    """HTML-safe ``text`` with ``<mark>`` around whole-token query matches.

    Terms come from the shared :func:`tokenize`, so the highlight set is
    exactly what BM25 matched on. Matching runs on the *raw* text and
    each segment is escaped separately — corpus HTML can never inject
    markup, and a term can never match inside an escaped entity like
    ``&amp;``. Whole-token lookarounds prevent marking substrings
    (``json`` inside ``jsonschema``).
    """
    terms = sorted(set(tokenize(query)), key=len, reverse=True)
    if not terms:
        return html.escape(text)
    pat = re.compile(
        "|".join(rf"(?<!\w){re.escape(t)}(?!\w)" for t in terms),
        re.IGNORECASE,
    )
    parts: list[str] = []
    last = 0
    for m in pat.finditer(text):
        parts.append(html.escape(text[last : m.start()]))
        parts.append(f"<mark>{html.escape(m.group(0))}</mark>")
        last = m.end()
    parts.append(html.escape(text[last:]))
    return "".join(parts)


def classify_outcome(
    bm25_rank: int | None, dense_ranks: list[int | None]
) -> str:
    """Label a query: ``BM25 wins`` / ``Dense wins`` / ``Tie`` / ``Both miss``."""
    best_dense = min((r for r in dense_ranks if r is not None), default=None)
    if bm25_rank is None and best_dense is None:
        return "Both miss"
    if bm25_rank is None or best_dense is None:
        return "Dense wins" if bm25_rank is None else "BM25 wins"
    if bm25_rank < best_dense:
        return "BM25 wins"
    if best_dense < bm25_rank:
        return "Dense wins"
    return "Tie"


def failure_rows(per_query: list[QueryOutcome], k: int) -> list[dict]:
    """Per-query rank table at cutoff ``k`` with a winner label per row.

    A rank beyond ``k`` is a miss at this cutoff — normalized to ``None``
    before classification so the table and the label agree.
    """
    by_query: dict[str, list[QueryOutcome]] = {}
    for o in per_query:
        by_query.setdefault(o.query_id, []).append(o)
    rows = []
    for qid, group in by_query.items():
        row = {
            "id": qid,
            "query": group[0].query,
            "type": group[0].query_type,
        }
        bm25_rank, dense_ranks = None, []
        for o in group:
            rank = o.rank if o.rank is not None and o.rank <= k else None
            row[o.config] = rank
            if o.kind == "bm25":
                bm25_rank = rank
            else:
                dense_ranks.append(rank)
        row["winner"] = classify_outcome(bm25_rank, dense_ranks)
        rows.append(row)
    return rows


def _explain(row: dict) -> str:
    """One-line why for a win/loss row, keyed on the query type."""
    if row["winner"] == "BM25 wins":
        return (
            "rare identifier — lexical match favors BM25"
            if row["type"] == "exact"
            else "lexical terms beat the semantic ranking here"
        )
    if row["winner"] == "Dense wins":
        return (
            "paraphrased query — semantic match favors dense"
            if row["type"] == "conceptual"
            else "semantic ranking beat the exact-term match"
        )
    return ""


@st.cache_resource(show_spinner="Indexing corpus…")
def build_engine(strategy_label: str, include_dense: bool) -> SearchEngine:
    """Chunk the corpus with ``strategy_label`` and build both indexes."""
    key, make_chunker = STRATEGIES[strategy_label]
    chunker = make_chunker()
    chunks = [
        c for doc, text in load_documents().items() for c in chunker.chunk(text, doc)
    ]
    bm25 = BM25Index()
    bm25.add(chunks)
    dense = DenseIndex(collection_name=f"ui-{key}") if include_dense else None
    if dense is not None:
        dense.add(chunks)
    return SearchEngine(dense_index=dense, bm25_index=bm25)


def _render_result(r: SearchResult, query: str, score_label: str) -> None:
    header_path = " › ".join(r.metadata.get("header_path", []))
    with st.expander(f"{r.rank}. {score_label} {r.score:.3f} — {r.parent_doc}"):
        if header_path:
            st.caption(header_path)
        content = r.content[:_SNIPPET_CHARS]
        if len(r.content) > _SNIPPET_CHARS:
            content += "\n…"
        st.markdown(
            f'<div style="white-space: pre-wrap">'
            f"{highlight_terms(content, query)}</div>",
            unsafe_allow_html=True,
        )


def _live_tab(dense_ok: bool) -> None:
    strategy = st.selectbox("Chunking strategy", list(STRATEGIES))
    try:
        engine = build_engine(strategy, dense_ok)
    except Exception as e:
        st.error(f"Indexing failed: {e}")
        return
    with st.form("search"):
        query = st.text_input("Query")
        k = st.slider("K", 1, 20, 5)
        submitted = st.form_submit_button("Search")
    if not submitted:
        return
    if not query.strip():
        st.info("Enter a query to compare BM25 and dense retrieval.")
        return
    try:
        t0 = time.perf_counter()
        bm25_hits = engine.search_bm25(query, k)
        bm25_ms = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter()
        dense_hits = engine.search_dense(query, k) if engine.dense else []
        dense_ms = (time.perf_counter() - t0) * 1000
    except Exception as e:
        st.error(f"Search failed: {e}")
        return
    left, right = st.columns(2)
    with left:
        st.subheader("BM25 (lexical)")
        st.caption(f"{bm25_ms:.1f} ms")
        if not bm25_hits:
            st.info("No matching chunks — zero term overlap.")
        for r in bm25_hits:
            _render_result(r, query, "BM25")
    with right:
        st.subheader("Dense (semantic)")
        if engine.dense is None:
            st.warning("Dense search unavailable — set OPENAI_API_KEY and reload.")
        else:
            st.caption(f"{dense_ms:.1f} ms")
            for r in dense_hits:
                _render_result(r, query, "cosine")


def _bench_tab() -> None:
    st.write(
        "Runs all 4 configurations over `data/eval_queries.json` and "
        "reports Hit Rate@K, Recall@K, MRR@K, and query latency."
    )
    if st.button("Run Benchmark", type="primary"):
        try:
            with st.status("Running benchmark…", expanded=True) as status:
                report = run_benchmark(
                    on_progress=lambda name: status.write(f"Indexing {name}…")
                )
                status.update(label="Benchmark complete", state="complete")
            st.session_state["report"] = report
        except (ConfigError, GroundTruthError) as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Benchmark failed: {e}")
    report = st.session_state.get("report")
    if report is None:
        st.info("Run the benchmark to see the metric comparison.")
        return

    df = pd.DataFrame(report.rows)
    df["k"] = df["k"].astype(str)
    st.dataframe(df, use_container_width=True, hide_index=True)
    for metric, label in [
        ("hit_rate", "Hit Rate@K"),
        ("mrr", "MRR@K"),
        ("p50_ms", "p50 query latency (ms)"),
    ]:
        st.markdown(f"**{label}**")
        st.bar_chart(df, x="config", y=metric, color="k", horizontal=True)

    st.subheader("Failure analysis")
    k = st.selectbox("K cutoff for the win/loss comparison", [3, 5, 10], index=1)
    rows = failure_rows(report.per_query, k)
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    for winner, label in [
        ("BM25 wins", "Queries where BM25 beat dense retrieval"),
        ("Dense wins", "Queries where dense retrieval beat BM25"),
    ]:
        subset = [r for r in rows if r["winner"] == winner]
        with st.expander(f"{label} ({len(subset)})"):
            for r in subset:
                st.markdown(f"- **{r['id']}** ({r['type']}): {r['query']} — {_explain(r)}")


def _load_streamlit_secrets() -> None:
    """Copy deployed-app secrets into the env vars ``validate_config`` reads.

    Streamlit Community Cloud exposes dashboard secrets via ``st.secrets``,
    not the environment, so bridge the two config keys before validation —
    env vars stay the single config seam. With no ``secrets.toml`` (local
    dev, tests), access raises and ``.env`` remains the source.
    """
    try:
        for key in ("OPENAI_API_KEY", "EMBEDDING_MODEL"):
            if not os.environ.get(key) and key in st.secrets:
                os.environ[key] = str(st.secrets[key])
    except Exception:
        pass


def main() -> None:
    _load_streamlit_secrets()
    st.set_page_config(page_title="SearchWorkbench", layout="wide")
    st.title("SearchWorkbench")
    dense_ok = True
    try:
        validate_config()
    except ConfigError as e:
        dense_ok = False
        st.warning(f"Dense search disabled — {e}")
    live, bench = st.tabs(["Live Search", "Benchmark Dashboard"])
    with live:
        _live_tab(dense_ok)
    with bench:
        _bench_tab()


if __name__ == "__main__":
    main()
