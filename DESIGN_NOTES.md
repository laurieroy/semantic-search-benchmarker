# Design notes

I make every design call; the agent proposes options, never decides for
me. One line each: decision + why.

**Corpus:** the pydantic docs are part of the retrieval corpus — moved
`docs/pydantic/` → `corpus/pydantic/`. Ingestion must glob
`corpus/**/*.md`, not just top-level files.

**Python:** staying on 3.13 (venv already synced; the spec's 3.11 pin
isn't required by anything in the stack).

## Resolved decisions (locked before M2)

- **Embedding model:** OpenAI `text-embedding-3-small` — 8191-token
  context covers the 1024-token chunk config; local MiniLM truncates at
  256. Tests record real outgoing requests as fixtures; never flash the
  key in the video.
- **Vector store:** `chromadb` — already declared/locked, metadata
  store included, and its distance-vs-similarity API is good M3 audit
  fodder. Tests use an ephemeral client.
- **`fastapi`/`uvicorn`:** no optional API mode — UI is Streamlit;
  prune the unused deps at M6 packaging. Maybe revisit later.
- **`corpus/api_spec_sample.md`:** removed — corpus is already
  identifier-dense (Fastify options, method signatures); an empty file
  just risks degenerate ingestion edge cases.
- **Ground truth:** `doc` + full header path (never chunk indices) —
  exercises the metadata seam end-to-end. Fixed chunks match via a
  line-range-intersection rule, so chunk metadata must carry line
  numbers; header paths are doc-scoped because names repeat across
  files.

## M4 decisions

- **BM25 tokenizer keeps `_` joined:** snake_case identifiers
  (`field_validator`, `validate_call`) stay exact tokens instead of
  dissolving into common words; all other punctuation splits so
  `server.maxRequestsPerSocket` still matches its parts.
- **Fixed chunker widens edges to whole characters:** a window that
  would split a multi-token character grows by a few tokens instead —
  no U+FFFD, no dropped characters, and every chunk stays a verbatim
  span; the small overshoot is irrelevant against the 8191-token limit.

## M5 decisions

- **Comparator runs both engines over one user-picked chunking:** the
  BM25-vs-Dense side-by-side stays apples-to-apples and also demos the
  chunking dimension; strategy switch rebuilds once per strategy
  (`st.cache_resource`).
- **`run_benchmark` returns a `BenchmarkReport`:** per-query ranks were
  already computed inside `_evaluate_config` and thrown away — the
  report surfaces them for failure analysis instead of duplicating
  metric math in the UI.
- **Every `DenseIndex` gets a uuid-suffixed collection (R7):** ephemeral
  `chromadb.Client()`s share one in-process system and chroma 1.5.9
  silently overwrites duplicate ids, so same-named collections leaked
  chunks across instances (verified `KeyError: 'b1'`). Uniqueness lives
  inside `DenseIndex` — callers keep passing semantic names.

## M6 decisions

- **Packaging: both paths** — Dockerfile + compose for the
  self-contained demo *and* `requirements.txt` + `st.secrets`→env bridge
  for Streamlit Cloud; the cloud path carries the submission URL and the
  prep was cheap either way.
