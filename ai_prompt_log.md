# AI Prompt Log

Model used (self-reported): devin/fusion — scaffold + corpus, Dec 2, 9;
devin/swe-2-high — config, docs + eval queries, M2 baseline, Dec 12

## M1: Environment & data prep

<details>
<summary>M1 log — prompts, audit notes, bugs</summary>

### Prompts

1. Scaffold (verbatim — devin/fusion → `3341753`):
   <details>
   <summary>prompt</summary>

   > Generate this folder structure. Skip file if already exists.
   > ├── pyproject.toml
   > ├── .env.example
   > ├── .gitignore
   > ├── README.md
   > ├── ai_prompt_log.md
   > ├── corpus/                     # Source technical documentation (Markdown/HTML)
   > │   └── api_spec_sample.md
   > ├── data/
   > │   └── eval_queries.json       # Labeled queries + ground truth chunk IDs
   > ├── src/
   > │   ├── __init__.py
   > │   ├── chunking.py             # Fixed vs. structural chunking logic
   > │   ├── indexer.py              # Dense (Chroma/FAISS) and Sparse (BM25) indices
   > │   ├── search.py               # Unified search interface
   > │   ├── benchmarker.py          # Metric calculation (Hit Rate, Recall, MRR)
   > │   └── app.py                  # Interactive search & benchmark dashboard
   > └── tests/
   >     ├── __init__.py
   >     ├── test_chunking.py        # Boundary & overlap validation tests
   >     ├── test_retrieval.py       # Deterministic search & score tests
   >     └── test_benchmarks.py      # Metric computation assertions

   </details>

2. Build retarget (verbatim — devin/fusion → `3341753`):
   <details>
   <summary>prompt</summary>

   > point `pyproject.toml` at `src/`

   </details>

3. Ignore file (verbatim — devin/swe-2-high → `aae93e7`):
   <details>
   <summary>prompt</summary>

   > create a .devinignore file. ask me if there isn't a default listing

   </details>

4. Corpus population (Fastify + pydantic docs — devin/fusion →
   `16e2180`) — prompt from prior session, needs verbatim paste:
   `[TODO: paste]`

5. `AGENTS.md` / `docs/work_plan.md` / `DESIGN_NOTES.md` authoring
   (devin/fusion `AGENTS.md` → `16e2180`; devin/swe-2-high rework +
   new docs → `aae93e7`) — prompt from prior session, needs verbatim
   paste: `[TODO: paste]`

6. M1 completion — design decisions, `api_spec_sample.md` removal,
   `data/eval_queries.json` authoring (devin/swe-2-high → `64ff288`):
   <details>
   <summary>prompt chain</summary>

   > Let's go through the decisions left for me to make. Give me
   > implications for each

   > 1. Open AI 2. chromadb 3. no need for optional API mode now, maybe
   > inmplement later  I need more informatin for 4 and 5

   > (multi-select answers: "Remove it" — api_spec_sample.md;
   > "Doc + header path" — ground-truth format)

   </details>

   Plan-mode approval → implementation: decisions appended to
   `DESIGN_NOTES.md`, empty file removed, eval set authored.

### Raw output / audit notes

- Scaffold created all missing files; skipped existing `pyproject.toml`,
  `.gitignore`, `README.md`. `.env.example` written as `OPENAI_API_KEY=`
  placeholder; `eval_queries.json` initialized as `[]`.
- `uv init` had created a `src/semantic_search_benchmarker/` package and
  a `[project.scripts]` entry pointing at its `main()` stub. Retargeted
  the build to `src/` (`module-name = "src"`, `module-root = ""`) and
  removed the stub package and script entry — layout now matches the
  spec's `from src.chunking import ...` convention.
- Added `[tool.pytest.ini_options]` (`testpaths`, `pythonpath=["."]`,
  `asyncio_default_fixture_loop_scope = "function"` to silence a
  pytest-asyncio deprecation warning).
- `.devinignore`: no documented default listing exists; contents chosen
  via user multi-select (secrets, Python/venv artifacts, index/cache
  data, OS/editor junk). Devin Desktop enforces `.devinignore`;
  standalone Devin CLI enforces `.gitignore` only. Note: `uv.lock` is
  not listed in `.devinignore` — if the agent cannot read it, that is a
  Devin Desktop built-in ignore (unverified), so version checks cannot
  rely on it.
- `corpus/api_spec_sample.md` removed (empty file, degenerate ingestion
  risk) — decision logged in `DESIGN_NOTES.md`.
- `data/eval_queries.json`: 20 labeled queries (10 exact, 10
  conceptual), ground truth = `doc` + `header_path` (never chunk
  indices), per DESIGN_NOTES. Verified by a fence-aware header walk:
  every cited header exists verbatim, is unique within its doc, and
  each `header_path` matches the doc's real ancestor chain.
- Pre-commit secrets/PII sweep on all files headed for commit:
  `grep -nE 'laurieroy|gmail|/Users/'` → no matches; key/token scan
  clean (only benign doc text). `pyproject.toml` author email predates
  this work (scaffold commit `3341753`).
- `uv run pytest -v` exits 5 ("collected 0 items") — expected; test
  files are empty stubs, so M1 has no real test gate yet.

### Bugs

- **Bad command suggestion (prior session, surfaced Dec 12):** an
  earlier session gave `grep '\\|'` for alternation inside single
  quotes. User-verified evidence: the shell passes `\\|` literally to
  grep, and in basic-regex mode that parses as escaped backslash +
  literal pipe — so it searched for the literal string
  `laurieroy\|gmail\|/Users/` and silently matched nothing. Root
  cause: BRE alternation is `\|` (one backslash); `\\|` conflates
  shell-escaping with regex-escaping. Fixed by re-running
  `grep -nE 'laurieroy|gmail|/Users/'` → exit 1, no matches. No code
  commit (command-level suggestion, not generated code).
- (Build retarget above was a design correction, not a defect in
  generated code.)

### Escaped defects

- None found.

</details>

## M2: Untouched AI baseline

<details>
<summary>M2 log — baseline prompt, raw output, run outcome</summary>

### Prompts

1. Baseline generation (verbatim — devin/swe-2-high): starter prompt from
   `docs/assignment.md` §4 Step 2, adapted only for locked
   `DESIGN_NOTES.md` decisions (Python 3.13, OpenAI
   `text-embedding-3-small`, ChromaDB, `doc` + `header_path` ground truth,
   `corpus/**/*.md` glob, `search.py` deliverable, runnable
   `python -m src.benchmarker`). The user also asked for a corpus-format
   check first; findings (mkdocs-flavored Markdown — `{attrs}` fences,
   indented fences, `!!!`/`???`/`///` admonitions, `#>` doctest lines,
   `<h1>` HTML openers) were folded into the prompt as a warning note.
   <details>
   <summary>prompt</summary>

   > You are a Staff Information Retrieval and Search Engineer. I need a
   > modular Python 3.13 semantic search and evaluation pipeline that
   > indexes technical Markdown documentation, evaluates multiple
   > chunking strategies, and benchmarks dense vector retrieval against
   > BM25 keyword search.
   >
   > Repository layout already exists: corpus/ (technical docs — glob
   > corpus/**/*.md recursively), data/eval_queries.json, and empty files
   > src/chunking.py, src/indexer.py, src/search.py, src/benchmarker.py.
   > Fill only those four files. Do not write tests. Do not touch app.py.
   >
   > Requirements:
   >
   > Ingestion & Chunking (src/chunking.py):
   >    - Implement `FixedSizeChunker(chunk_size: int, chunk_overlap: int)`
   >      that splits text on whitespace/tokens using `tiktoken`.
   >    - Implement `StructureAwareChunker()` that splits on Markdown
   >      headers (#, ##, ###) while preserving code blocks (```) intact
   >      inside their parent sections. Note: the corpus is
   >      mkdocs-flavored Markdown — fences may carry annotations like
   >      ```python {group="x"}, may be indented inside list items, and
   >      the docs contain admonitions (!!!, ???, ///). Fences must never
   >      be split regardless.
   >    - Each chunk must be a Pydantic model `DocumentChunk` with:
   >      chunk_id (str), content (str), metadata (dict with header
   >      hierarchy, line numbers), and parent_doc (str).
   >
   > Dual Indexing (src/indexer.py):
   >    - Dense Vector Store: Use ChromaDB to embed and store chunks using
   >      OpenAI's `text-embedding-3-small`. Load the API key via
   >      python-dotenv from OPENAI_API_KEY. Normalize embeddings to unit
   >      length for cosine distance.
   >    - Sparse Keyword Index: Use `rank_bm25.BM25Okapi` with tokenized,
   >      lower-cased, punctuation-stripped text.
   >
   > Unified Search (src/search.py):
   >    - A standardized `SearchResult` Pydantic model and a unified
   >      search interface that queries either index and returns ranked
   >      results.
   >
   > Benchmark Engine (src/benchmarker.py):
   >    - Ingest evaluation dataset `data/eval_queries.json`: each entry
   >      has id, query, query_type, and ground_truth
   >      {"doc": "corpus/<file>.md", "header_path": [<hierarchical header
   >      titles>]}. Ground truth is doc + header path — never chunk
   >      indices.
   >    - Implement retrieval evaluation computing:
   >      - Hit Rate@K (fraction of queries where a relevant chunk
   >        appears in top-K)
   >      - Recall@K
   >      - Mean Reciprocal Rank (MRR@K = average of 1 / rank of first
   >        relevant chunk)
   >      - Latency (p50 and p95 query latency in milliseconds)
   >    - Benchmark 4 configurations across the same dataset:
   >      1. BM25 (Baseline)
   >      2. Dense Vector (Small Chunks: 256 tokens)
   >      3. Dense Vector (Large Chunks: 1024 tokens)
   >      4. Dense Vector (Structure-Aware Chunking)
   >    - Runnable via `uv run python -m src.benchmarker`, printing a
   >      results table.
   >
   > Clean Code Standards:
   >    - Typed functions, clear docstrings, and decoupled search
   >      interfaces returning a standardized `SearchResult` model.
   >
   > Provide production-grade, well-commented code split into
   > `chunking.py`, `indexer.py`, `search.py`, and `benchmarker.py`.

   </details>

   Deliberately left out of the prompt: the fixed-chunk relevance rule
   (line-range intersection with the ground-truth section). The baseline
   invented its own mapping — surface for the M3 ground-truth-leakage
   audit.

### Raw output / audit notes

- Single-pass generation, no self-correction, no review. Output
  committed as-is, tagged `baseline`.
- `src/chunking.py` (168 lines): `DocumentChunk`; `header_events()`
  fence-aware header walk shared by both chunkers and the benchmarker;
  `FixedSizeChunker` (tiktoken `cl100k_base`, line-aligned token map for
  `start_line`/`end_line`, enclosing `header_path` per chunk);
  `StructureAwareChunker` (one chunk per header span; preamble chunk
  with empty `header_path`; indented + annotated fences toggle fence
  state).
- `src/indexer.py` (123 lines): shared `tokenize()` (lowercase,
  punctuation-stripped); `DenseIndex` (OpenAI `text-embedding-3-small`
  via `load_dotenv`, L2-normalized embeddings, ChromaDB ephemeral client
  with `hnsw:space: cosine`, score = `1 - distance`, embedding batch of
  256); `BM25Index` (`BM25Okapi` over tokenized content).
- `src/search.py` (68 lines): `SearchResult` model + `SearchEngine`
  (`search_dense`, `search_bm25`, combined `search`).
- `src/benchmarker.py` (197 lines): corpus loader (`corpus/**/*.md`),
  `_section_span` resolves `doc` + `header_path` to a line span
  (subsection-inclusive), `relevant_chunk_ids` = line-range
  intersection, `hit_rate_at_k` / `recall_at_k` / `mrr_at_k` (miss =
  0.0), `run_benchmark` over 4 configs at K=3,5,10 with p50/p95 latency;
  `__main__` prints a results table.
- BM25 baseline config uses fixed-256 chunks (same chunk set as the
  dense-256 config, so BM25-vs-dense comparisons share chunks).
- Real run (`uv run python -m src.benchmarker` on the real corpus +
  20-query eval set, commit `ce39ea9`, tag `baseline`): completed
  cleanly, exit 0. Results as produced (K=3/5/10):

  | config | hit@5 | recall@5 | mrr@5 | p50 ms | p95 ms |
  |---|---|---|---|---|---|
  | BM25 (fixed-256) | 0.60 | 0.41 | 0.48 | 0.4 | 0.6 |
  | Dense (fixed-256) | 0.95 | 0.62 | 0.83 | 236.3 | 908.6 |
  | Dense (fixed-1024) | 0.95 | 0.90 | 0.83 | 211.0 | 294.2 |
  | Dense (structure) | 1.00 | 0.97 | 0.80 | 208.2 | 307.3 |

  Observed, not yet explained (M3 audit questions, not fixes):
  BM25 recall is low partly because fixed-256 yields many relevant
  chunks per section (denominator effect); dense fixed-256 p95 is
  ~3× its p50 and ~3× the other dense configs' p95 (likely first-run
  API warmup, unverified); BM25 hit rate 0.60–0.70 on an
  identifier-heavy eval set is lower than the assignment's BM25
  premise predicts — worth an M3 look at whether `tokenize`
  asymmetry or backticked identifiers are involved.
- `EMBEDDING_MODEL` read from env (`EMBEDDING_MODEL` var, default
  `text-embedding-3-small`) — model names are env-driven per repo rules;
  `.env.example` updated with both placeholders.
- Pre-commit secrets/PII sweep on the four `src/*.py` files:
  `grep -nE 'laurieroy|gmail|/Users/|sk-...|api_key|token'` → no
  matches (only this log file matched, quoting the sweep pattern
  itself). No keys hard-coded.

### Bugs

- No runtime failures; the baseline ran end-to-end first try. Correctness
  of metrics/rankings is deliberately unaudited — M3's job.
- One mid-generation self-correction logged for honesty: `EMBEDDING_MODEL`
  was initially hard-coded; repo rules require model names from env vars,
  so it became `os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")`
  and `.env.example` gained the placeholder. Also `load_dotenv()` was
  moved to module top so the var is loaded before the getenv default —
  that ordering slip would have been a real bug (env override silently
  ignored).

### Escaped defects

- None found yet — none could be found, since M2 intentionally ships
  unaudited code. Escapes attributed to M2 will be tallied when the M3
  audit reports.

</details>
