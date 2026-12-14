# AI Prompt Log

Model used (self-reported): devin/fusion — scaffold + corpus, Dec 2, 9;
devin/swe-2-high — config, docs + eval queries, M2 baseline, Dec 12;
Claude Opus — M3 audit, Dec 13;
devin/swe-2-high — M4 tests + fixes, Dec 13;
Claude Opus 5.5 — M4 independent review + review fixes, Dec 13;
devin/swe-2-high — M6 packaging + README, Dec 13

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

## M3: Cross-model audit

<details>
<summary>M3 log — audit prompts, checklist, findings with snippets</summary>

### Prompts

Audit model: Claude Opus (self-reported), new session — different
model from M2 (devin/swe-2-high), so the cross-model requirement is
met. Review only; no `src/` edits. Audited tag `baseline` (`ce39ea9`);
`git diff baseline -- src/` is empty, so line numbers match the tag.

<details>
<summary>prompt chain (verbatim)</summary>

> Implement M3 in [work_plan.md] giving the git swtich cmd first

> Go ahead with opus

> I've switched. Add a step, Grab a code snippet of each issue to add
> to [ai_prompt_log.md] or stop so that i can

</details>

### §4 Step 3 checklist

| Check | Verdict | Evidence |
|---|---|---|
| Ground-truth leakage | PASS w/ caveat | `doc` + `header_path` → `_section_span` → line-range intersection (`benchmarker.py:76-95`); no chunk-index dependence. Caveat: a 1-line overlap counts as relevant — generous, but locked in `DESIGN_NOTES.md` → accept |
| Distance vs similarity inversion | PASS | `hnsw:space: cosine` + unit-normalized vectors; score = `1.0 - dist` (`indexer.py:55,100`) = cosine similarity; Chroma returns ascending distance |
| BM25 query/doc tokenizer mismatch | PASS on symmetry | one shared `tokenize()` at ingestion (`indexer.py:115`) and query (`indexer.py:123`) — but see F1 |
| Severed code blocks | PASS (structure-aware) | fence-aware `header_events` (`chunking.py:52-61`) splits only at real headers. Fixed chunker severs fences by design (contrast config) → accept; latent issue = F5 |
| MRR miss = 0.0 | PASS | `mrr_at_k` slices `r[:k]`; miss → 0.0; empty input → 0.0 (`benchmarker.py:111-122`) |

### Findings

Format: file:line · severity · one-line root cause · verdict. Impact of
F1–F4 on the M2 figures is a hypothesis until the M4 tests confirm it.

- **F1 — BM25 tokenizer merges compound identifiers** ·
  `src/indexer.py:31,40` · medium · punctuation is deleted instead of
  replaced by a space, so `server.maxRequestsPerSocket` (corpus
  `Server.md:201`) → `servermaxrequestspersocket`,
  `fastify.decorateReply()` → `fastifydecoratereply`, `Request/Reply` →
  `requestreply` (verified by running the tokenizer logic); a query
  token `maxrequestspersocket` cannot match. Plausible contributor to
  BM25 hit@5 = 0.60. **Fix in M4.**

  ```python
  _PUNCT_TABLE = str.maketrans("", "", string.punctuation)
  ...
      return text.lower().translate(_PUNCT_TABLE).split()
  ```

- **F2 — Silent ground-truth resolution failure** ·
  `src/benchmarker.py:85-87,107` · medium · an unresolved
  `header_path` yields an empty relevant set: the query scores 0 on
  hit/MRR and is dropped from recall (`if n > 0`) with no warning — a
  stale label is indistinguishable from a retrieval miss. **Fix in M4.**

  ```python
      span = _section_span(docs[ground_truth["doc"]], ground_truth["header_path"])
      if span is None:
          return set()
  ...
      vals = [sum(r[:k]) / n for r, n in zip(ranked_hits, n_relevant) if n > 0]
  ```

- **F3 — No startup env validation** · `src/indexer.py:26-28,52` ·
  medium · `EMBEDDING_MODEL` / `OPENAI_API_KEY` are used unvalidated;
  bad values surface as raw API errors mid-run, not named config errors
  (violates AGENTS.md "every env var has an invalid-value path").
  **Fix in M4.**

  ```python
  load_dotenv()

  EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
  ...
          self._openai = openai_client or OpenAI()
  ```

- **F4 — BM25 returns zero-score chunks as hits** ·
  `src/indexer.py:123-125` · low · top-k `argsort` includes score-0
  docs, so a query with no term overlap still returns K arbitrary
  "results". **Fix in M4.**

  ```python
          scores = self._bm25.get_scores(tokenize(query_text))
          top = np.argsort(scores)[::-1][:k]
          return [(self._chunks[i], float(scores[i])) for i in top]
  ```

- **F5 — Latent nested-fence toggle** · `src/chunking.py:25,54-55` ·
  low, latent · any leading ` ``` ` toggles fence state, so a
  4-backtick fence containing ` ``` ` would desync. Corpus has zero
  4-backtick or `~~~` fences (verified by grep). **Accept.**

  ```python
  _FENCE_RE = re.compile(r"^\s*```")
  ...
          if _FENCE_RE.match(line):
              in_fence = not in_fence
  ```

- **F6 — First matching header path wins** ·
  `src/benchmarker.py:60-65` · low · duplicate header paths resolve to
  the first occurrence; eval-set paths verified unique in M1.
  **Accept.**

  ```python
      for line, level, title in events:
          stack = [(lvl, t) for lvl, t in stack if lvl < level]
          stack.append((level, title))
          if [t for _, t in stack] == header_path:
              target_line, target_level = line, level
              break
  ```

Tally: 4 to fix in M4 (F1–F4), 2 accepted (F5, F6).

### Bugs

- The audit itself found no bugs in its own deliverable (docs-only).
- F1–F4 are defects found in M2's code — logged here as escapes (see
  below); each gets its own fix commit in M4 with before/after diffs.

### Escaped defects

- **4 escapes, all originating in M2:** F1 (tokenizer merge), F2
  (silent ground-truth failure), F3 (no env validation), F4 (zero-score
  hits). M2 intentionally shipped unaudited code, so these are expected
  escapes, not gate failures. Fix commits land in M4.

</details>

## M4: Hardening + QA suite

<details>
<summary>M4 log — test suite, F1–F4 fixes, real-run figures</summary>

### Prompts

1. Milestone prompt (verbatim — devin/swe-2-high):
   <details>
   <summary>prompt</summary>

   > Implement M4

   </details>

   Design-checkpoint answers before first test (user multi-select):
   F2 = "Raise named error" (after asking for implications); F3 =
   "Separate config fn" (`validate_config()` at `run_benchmark` start);
   independent review = "Separate session" (user runs it).

2. Commit-hygiene corrections (verbatim — devin/swe-2-high):
   <details>
   <summary>prompts</summary>

   > stop. i'll uncommit and do each singly

   > M4: also log the fixes from the last 4 commits

   </details>

### Raw output / audit notes

- 18 tests across `tests/test_chunking.py`, `test_retrieval.py`,
  `test_benchmarks.py`, written red-first against the baseline: 6 red
  (F1 compound identifier, F2 unresolvable ground truth, F3 ×3
  `validate_config` import errors, F4 zero-score hits), 12 green on
  already-correct seams (chunk overlap, fence integrity, dense
  paraphrase via scripted fake embeddings client, metric math).
- Dense paraphrase test uses a scripted fake `embeddings.create` that
  records the real outgoing request through `DenseIndex.embed` (model +
  input batch) — no API key, no network; ephemeral `chromadb.Client()`.
- Fixes landed one commit each: F1 `2f29fda`, F2 `636766b`,
  F3 `df90f41`, F4 `8faf941` (after two staging races — see Bugs).

#### F1 — BM25 tokenizer merges compound identifiers · `src/indexer.py` · `2f29fda`

Before:

```python
_PUNCT_TABLE = str.maketrans("", "", string.punctuation)
```

After:

```python
_PUNCT_TABLE = str.maketrans(string.punctuation, " " * len(string.punctuation))
```

Punctuation becomes a separator: `server.maxRequestsPerSocket` →
`server maxrequestspersocket`. Red→green:
`test_bm25_ranks_compound_identifier_first` (baseline ranked a TLS doc
over the target).

#### F2 — silent ground-truth resolution failure · `src/benchmarker.py` · `636766b`

Before:

```python
    span = _section_span(docs[ground_truth["doc"]], ground_truth["header_path"])
    if span is None:
        return set()
```

After: `GroundTruthError(LookupError)`; shared `_resolve_span` raises
on missing doc / unresolved path; `_validate_ground_truth` resolves all
labels in `run_benchmark` before chunking, indexing, or API calls —
fail fast, no spend.

```python
    s, e = _resolve_span(ground_truth, docs)
```

Full after-diff: `git show 636766b -- src/benchmarker.py`.

#### F3 — no startup env validation · `src/indexer.py`, `src/benchmarker.py` · `df90f41`

Before:

```python
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
```

After: `ConfigError(ValueError)`; `validate_config()` raises named
errors for unset/blank `OPENAI_API_KEY` and blank `EMBEDDING_MODEL`;
`_embedding_model()` reads env lazily at call time (monkeypatchable,
and consistent with `load_dotenv()` at import); `run_benchmark` calls
`validate_config()` first. Full after-diff:
`git show df90f41 -- src/indexer.py src/benchmarker.py`.

#### F4 — BM25 returns zero-score chunks as hits · `src/indexer.py` · `8faf941`

Before:

```python
        return [(self._chunks[i], float(scores[i])) for i in top]
```

After:

```python
        return [(self._chunks[i], float(scores[i])) for i in top if scores[i] > 0]
```

### Boundary review notes (agent-run pre-merge; full checklist per skill)

- `string.punctuation` is ASCII-only — em-dashes/curly quotes stay
  joined to tokens; symmetric on both sides → no query/doc asymmetry,
  coverage gap only. Accept.
- Post-F4, queries matching only negative-idf terms can return `[]` —
  no informative overlap is arguably correct. Accept.
- Malformed eval entries (missing `id`/`ground_truth` keys) raise a
  bare `KeyError` naming the key, not the entry — adjacent to F2;
  flagged, out of scope for this milestone.
- `BM25Index.add` rebuilds the index per call — fine one-shot; if M5's
  UI ever calls it incrementally it's O(n²). Latent note.
- `DenseIndex` built without `validate_config` surfaces raw
  `OpenAIError` on a missing key — M5 should call `validate_config()`
  or catch for friendly display.
- camelCase compounds unchanged: query `decorateReply` still won't
  match doc tokens `decorate`+`reply` — same as baseline, not a
  regression.

### Real run (post-fix)

`uv run python -m src.benchmarker` on the real corpus + 20-query eval
set at `8faf941` — clean exit, `GroundTruthError`/`validate_config`
pre-flight passed silently:

| config | K | hit | recall | mrr | p50 ms | p95 ms |
|---|---|---|---|---|---|---|
| BM25 (fixed-256) | 3 | 0.60 | 0.35 | 0.51 | 0.5 | 0.7 |
| BM25 (fixed-256) | 5 | 0.60 | 0.40 | 0.51 | 0.5 | 0.7 |
| BM25 (fixed-256) | 10 | 0.70 | 0.49 | 0.52 | 0.5 | 0.7 |
| Dense (fixed-256) | 3 | 0.90 | 0.58 | 0.82 | 208.0 | 651.1 |
| Dense (fixed-256) | 5 | 0.95 | 0.61 | 0.83 | 208.0 | 651.1 |
| Dense (fixed-256) | 10 | 1.00 | 0.81 | 0.83 | 208.0 | 651.1 |
| Dense (fixed-1024) | 3 | 0.90 | 0.80 | 0.82 | 194.4 | 285.3 |
| Dense (fixed-1024) | 5 | 0.95 | 0.90 | 0.83 | 194.4 | 285.3 |
| Dense (fixed-1024) | 10 | 1.00 | 0.98 | 0.83 | 194.4 | 285.3 |
| Dense (structure) | 3 | 0.95 | 0.93 | 0.79 | 212.9 | 307.9 |
| Dense (structure) | 5 | 1.00 | 0.97 | 0.80 | 212.9 | 307.9 |
| Dense (structure) | 10 | 1.00 | 0.97 | 0.80 | 212.9 | 307.9 |

Deltas vs M2 baseline @5: BM25 mrr 0.48→0.51 (+0.03), hit 0.60→0.60,
recall 0.41→0.40 — F1 confirmed as a real bug (the red test proved the
term couldn't match), but on the real corpus it lifts ranking quality
inside top-5 rather than adding hits; the M3 hypothesis that F1 drove
the low hit rate is only partially supported. Dense configs unchanged
(dense path untouched). Dense-256 p95 908→651 — cause unverified
(first-run API warmup is a hypothesis, not measured).

### Bugs

- **Staging race 1 (process):** the tests commit `752ff3d` bundled the
  F1 `indexer.py` fix — it was still staged when the commit ran. User
  reset and re-committed singly (`f8c807b` tests, `2f29fda` F1).
  Root cause: `git add` batched files while the agent was mid-edit on
  the same file. No code defect.
- **Staging race 2 (process):** the F3 commit `0bde432` bundled F4 —
  the F4 edit landed in the working tree while the F3 commit ran.
  User reset (`git reset --mixed HEAD~1`), staged F3 hunks via
  `git add -p` (y,y,n), committed singly (`df90f41`, `8faf941`). Same
  root cause; process slip, not a code defect. Lesson: the agent holds
  same-file edits until the prior commit lands.

### Independent review (separate session: Claude Opus 5.5, self-reported)

Reviewed `main...m4-tests` against `docs/assignment.md`,
`docs/work_plan.md`, and AGENTS.md invariants. Log-only per user
decision; no `src/` or `tests/` edits in this pass.

- **R1 — vacuous code-fence tests** · `tests/test_chunking.py:45-49` ·
  high · the only header-like line in the fixture fence is
  `      # not a header` (indented); `_HEADER_RE` requires `#` at
  column 0, so it never matches. Both fence tests stay green with
  fence tracking deleted from `header_events` — spec Test 2 unproven.
  Root cause: fixture never puts a column-0 `# ...` inside a fence.
  **Fixed pre-merge — `be48e01`.**

  ````python
  # tests/test_chunking.py — fixture fence
    ```python {group="x"}
    def example():
        # not a header
        return 1
    ```

  # src/chunking.py:22 — header regex anchors # at column 0
  _HEADER_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
  ````
- **R2 — F1 fix splits snake_case** · `src/indexer.py:52` · medium ·
  `_` is in `string.punctuation`, so `field_validator` →
  `field validator`, `@validate_call` → `validate call` (eval q06/q07)
  — common words, lost exact-identifier precision; BM25 hit@5 stayed
  0.60. `test_bm25_ranks_rare_identifier_first` passes only because the
  4-chunk toy corpus lacks "custom"/"config". Root cause: separator set
  over-broad. **Fixed pre-merge — `1d17d0d`.**

  ```python
  # src/indexer.py:52 — string.punctuation includes "_"
  _PUNCT_TABLE = str.maketrans(string.punctuation, " " * len(string.punctuation))
  ...
      return text.lower().translate(_PUNCT_TABLE).split()

  # tokenize("field_validator") -> ["field", "validator"]
  ```
- **R3 — no ties test** · `tests/test_benchmarks.py` · spec Test 5
  requires "missed ranks and ties"; BM25 `np.argsort(...)[::-1]` tie
  order is unstable. **Fixed pre-merge — `d69a1b3`.**
- **R4 — overlap test is token-only** · `tests/test_chunking.py:15-28`
  · spec Test 1 says "without character drops"; test re-encodes ASCII
  text and never checks source reconstruction. A window can split a
  multi-token character → `decode` emits U+FFFD (27 corpus lines carry
  emoji/CJK-range chars). **Fixed pre-merge — `d7acb41`.**
- **R5 — F2 fail-fast ordering untested** · `src/benchmarker.py:185-190`
  · no test proves `GroundTruthError` fires before any `DenseIndex` /
  embedding call. **Fixed pre-merge (test only) — `11473a9`.**
- **R6 — model env validated stripped, used unstripped** ·
  `src/indexer.py:36-50` · `" text-embedding-3-small"` passes
  `validate_config` then fails at the API; a model typo has no named
  error path. **Strip fixed pre-merge — `69badf5`; typo path stays
  open (an allowlist would hard-code model names, against AGENTS.md).**
- **R7 — ephemeral Chroma state may be shared (unverified)** ·
  `src/indexer.py:77` · `chromadb.Client()` instances may share one
  in-process system, so a second `run_benchmark` (M5 "Run Benchmark")
  could hit existing collections (duplicate-ID adds, `_chunks`
  drift/KeyError). **M5 lifecycle note — verify first.**
- **R8 — `load_dotenv()` at import** · `src/indexer.py:26` · loads the
  real `.env` into pytest; tests stay deterministic only via
  monkeypatch. **Note.**
- **R9 — config tests assert `ValueError`** ·
  `tests/test_retrieval.py:120-134` · not the named `ConfigError`.
  **Fixed pre-merge — `69badf5`.**
- Verified OK: `1 - dist` on cosine space with unit-norm vectors;
  shared tokenizer symmetry; MRR miss = 0.0 and no credit outside
  top-K; doc-scoped ground truth; 18-test count and 6-red claim; F4
  compatible with metric slicing; no secrets in the diff.

### Review fixes (pre-merge, on `m4-tests`)

<details>
<summary>prompt chain (verbatim — Claude Opus 5.5)</summary>

> Check the spec, work plan and audit log. Perform an independent
> review of code and fixes

> do not log, just a questions. should i now make a m4fixes branch and
> fix what was found in the independent audit or what do you
> recommend? Also, what about code snippets for issues

> Add snippets for R1, R2

> plan fixes. for `_validate_ground_truth` stops at the **first** bad
> label (benchmarker.py:101-104). If three labels broke, you'd find and
> fix them one run at a time. Implement Two small improvements are
> possible, though neither is required for M4:
>
> 1. **Collect all errors, then raise once:** a single
>    `GroundTruthError` listing every bad label.
> 2. **"Did you mean" hint:** add the closest real header paths in
>    that doc to the error message, to make the fix quicker.

(multi-select answers: branch = "m4-tests (pre-merge)"; R2 = "Keep `_`
joined"; scope = R3, R4, R5, R6; ground-truth errors = "Both, same
batch"; R4 option = "A" — widen window edges)

</details>

Workflow: one commit per finding, red test first (user-run), then fix.
Test-only fixes (R1, R5) proven by user-run mutation checks instead of
red-first. Suite 18 → 28 tests, all green.

#### R1 — fence test exercises fence tracking · `tests/test_chunking.py` · `be48e01`

Before: fixture comment indented (`      # not a header`), never matched
by `_HEADER_RE`. After: new fixture with a column-0 comment inside a
```` ```bash ```` fence:

````python
_COLUMN0_COMMENT_DOC = """\
# Guide

## Install

```bash
# install deps
pip install example
```
...
"""
````

Mutation check (user-run): commenting out `if in_fence: continue` in
`header_events` → new test FAILED, both pre-existing fence tests still
PASSED — confirms R1 (old tests vacuous). Reverted; `git diff` empty.

#### R2 — keep `_` joined in BM25 tokens · `src/indexer.py` · `1d17d0d` (decision `2b563b2`)

Before:

```python
_PUNCT_TABLE = str.maketrans(string.punctuation, " " * len(string.punctuation))
...
    return text.lower().translate(_PUNCT_TABLE).split()
```

After:

```python
_SEPARATORS = string.punctuation.replace("_", "")
_PUNCT_TABLE = str.maketrans(_SEPARATORS, " " * len(_SEPARATORS))
...
    tokens = (t.strip("_") for t in text.lower().translate(_PUNCT_TABLE).split())
    return [t for t in tokens if t]
```

Red→green: `test_tokenize_keeps_snake_case_joined` (got
`['use', 'field', 'validator']`) and
`test_bm25_snake_case_identifier_beats_common_word_decoy` (decoy ranked
1st).

#### R3 — stable BM25 tie order · `src/indexer.py` · `d69a1b3`

Before: `top = np.argsort(scores)[::-1][:k]`. After:
`top = np.argsort(-scores, kind="stable")[:k]`. Red→green:
`test_bm25_tied_scores_keep_insertion_order` (got `['t2', 't1']`).
Added green-on-arrival `test_metrics_with_multiple_relevant_in_top_k`
(spec Test 5 "ties").

#### R4 — fixed-chunk edges snap to character boundaries · `src/chunking.py` · `d7acb41` (decision `8f692d6`)

Before:

```python
            window = tokens[start : start + self.chunk_size]
            start_line = token_lines[start]
            end_line = token_lines[start + len(window) - 1]
```

After:

```python
        boundary = [enc.decode_single_token_bytes(t)[0] & 0xC0 != 0x80 for t in tokens]
        boundary.append(True)
        ...
            s, e = start, min(start + self.chunk_size, len(tokens))
            while not boundary[s]:
                s -= 1
            while not boundary[e]:
                e += 1
            window = tokens[s:e]
```

Red→green: `test_fixed_chunks_never_split_multi_token_characters` (got
`'line 0: �'`). Windows may exceed `chunk_size` by a few tokens only
where a character straddles an edge; ASCII windows unchanged.

#### R5 — fail-fast ordering test · `tests/test_benchmarks.py` · `11473a9`

Test-only: `run_benchmark` with a bad label and both `BM25Index` and
`DenseIndex` patched to raise. Mutation check (user-run): commenting
out `_validate_ground_truth(queries, docs)` → FAILED with "index built
before ground truth was validated". Reverted; `git diff` empty.

#### R6/R9 — strip model env; assert `ConfigError` · `src/indexer.py`, `tests/test_retrieval.py` · `69badf5`

Before: `return os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)`.
After: `... DEFAULT_EMBEDDING_MODEL).strip()`; `validate_config` drops
its redundant strip. Red→green:
`test_embedding_model_env_is_stripped_in_outgoing_request` (outgoing
request carried `'  text-embedding-3-small \n'`). Config tests now
assert `ConfigError`.

#### Ground-truth errors: collect all · `src/benchmarker.py` · `32fa1ec`

Before: `_validate_ground_truth` raised on the first bad label. After:
collects every failure, raises one `GroundTruthError`
(`"2 unresolvable ground-truth label(s):\n  q-bad1: …\n  q-bad2: …"`).
Red→green: `test_validate_ground_truth_reports_every_bad_label_at_once`.

#### Ground-truth errors: "did you mean" · `src/benchmarker.py` · `19a330d`

New `_header_paths(text)` — one header-stack walk shared by
`_section_span` and the hint (first match still wins, F6). New
`_did_you_mean` via stdlib `difflib.get_close_matches(n=3,
cutoff=0.6)`. Example:
`header_path ['Alpha', 'Bta'] not found in 'doc.md'; did you mean: Alpha > Beta`.
Red→green: `test_unresolvable_ground_truth_suggests_closest_match`.

#### Real run (post-review-fixes)

`uv run python -m src.benchmarker` at `19a330d` (R6 in working tree,
committed after as `69badf5`; R6 cannot affect BM25 or chunking):

| config | K | hit | recall | mrr | p50 ms | p95 ms |
|---|---|---|---|---|---|---|
| BM25 (fixed-256) | 3 | 0.65 | 0.39 | 0.53 | 0.4 | 0.7 |
| BM25 (fixed-256) | 5 | 0.65 | 0.39 | 0.53 | 0.4 | 0.7 |
| BM25 (fixed-256) | 10 | 0.70 | 0.48 | 0.54 | 0.4 | 0.7 |
| Dense (fixed-256) | 3 | 0.90 | 0.58 | 0.82 | 209.0 | 919.3 |
| Dense (fixed-256) | 5 | 0.95 | 0.62 | 0.83 | 209.0 | 919.3 |
| Dense (fixed-256) | 10 | 1.00 | 0.81 | 0.83 | 209.0 | 919.3 |
| Dense (fixed-1024) | 3 | 0.90 | 0.80 | 0.82 | 202.6 | 218.7 |
| Dense (fixed-1024) | 5 | 0.95 | 0.90 | 0.83 | 202.6 | 218.7 |
| Dense (fixed-1024) | 10 | 1.00 | 0.98 | 0.83 | 202.6 | 218.7 |
| Dense (structure) | 3 | 0.95 | 0.93 | 0.79 | 190.6 | 227.9 |
| Dense (structure) | 5 | 1.00 | 0.97 | 0.80 | 190.6 | 227.9 |
| Dense (structure) | 10 | 1.00 | 0.97 | 0.80 | 190.6 | 227.9 |

Deltas vs post-F1–F4 @5: BM25 hit 0.60→0.65 (+1 query), mrr
0.51→0.53, recall 0.40→0.39 — attributable to R2 (identical figures
in the post-R2 run before R3/R4). Dense metrics unchanged; R4 did not
move any fixed-chunk metric on this corpus. Dense-256 p95 swings
612–919 ms across runs while other configs stay ~220–310; it is the
first dense config to run, consistent with warmup — still unmeasured.

#### Bugs

- **Own-fix boundary bug (caught pre-commit):** the first R2 draft
  kept `_` joined but left edge underscores attached. Evidence: corpus
  grep found Markdown `_emphasis_` throughout `Encapsulation.md` (q18
  ground truth) — `_root context_` would tokenize to `_root`,
  `context_` and miss query `root context`; `__proto__` (q02) likewise.
  Root cause: separator change didn't consider underscore as Markdown
  markup. Fixed in the same commit `1d17d0d` (edge strip + test case).
- **Uncommitted R6 (process):** R6 edits sat in the working tree while
  items 7–8 were committed (`32fa1ec`, `19a330d`); suite runs were
  green against the working tree, masking it. Caught via
  `git status`; committed as `69badf5`. Root cause: the commit command
  was not run after the R6 green run. No code defect.

### Escaped defects

- None. R1–R9 were found by the independent review before merge — M4's
  DoD (independent review + merge) was not yet met, so they are
  pre-merge findings, not escapes. R6 typo path, R7 (verify in M5),
  R8 remain open notes.

</details>


## M5: SearchWorkbench UI (`src/app.py`)

<details>
<summary>M5 log — UI, R7 verified+fixed, per-query report, browser QA</summary>

### Prompts

1. Milestone prompt (verbatim — devin/swe-2-high):
   <details>
   <summary>prompt</summary>

   > Implement m5

   </details>

   Design-checkpoint answers before first test (user multi-select):
   comparator = "Strategy selector, both engines" (BM25 and Dense over
   the same user-picked chunk set); benchmark API = "Report object
   return" (`run_benchmark -> BenchmarkReport`); test scope = "Helper
   unit tests + AppTest smoke".

### Raw output / audit notes

- R7 **verified real** before writing app code. Probe (read-only, no
  repo writes): two `chromadb.Client()` instances share one in-process
  ephemeral system (`list_collections` from the second sees the first's
  collection → `SHARED`); chromadb 1.5.9 `add` on a duplicate id
  silently overwrites instead of raising. Failure mode in-app: a second
  `run_benchmark` (or a UI index reusing a benchmark collection name)
  queries a collection containing another instance's docs →
  `self._chunks[cid]` `KeyError`. Reproduced deterministically by the
  new regression test: two `DenseIndex` with `collection_name="shared"`
  → `KeyError: 'b1'`. Fix: `DenseIndex` suffixes each collection name
  with `uuid4().hex[:8]` — private collection per instance, callers
  unchanged. Red→green:
  `test_dense_indexes_with_same_name_are_isolated`.
- `run_benchmark` now returns `BenchmarkReport{rows, per_query}`;
  `_evaluate_config` surfaces the first-relevant rank it already
  computed as `QueryOutcome{query_id, query, query_type, config, kind,
  rank, n_relevant}`. `kind` ("bm25"/"dense") exists so the UI never
  parses display names. Optional `on_progress(name)` callback drives
  `st.status` updates. `main()` updated; existing tests untouched and
  still green.
- `src/app.py`: two tabs — Live comparator (strategy selector →
  `st.cache_resource`'d `SearchEngine` over identical chunk sets,
  K slider, side-by-side results, score labels + per-backend latency,
  `<mark>` highlights on `html.escape`d content inside the only
  `unsafe_allow_html` call) and Benchmark dashboard (Run Benchmark →
  `st.status` progress → metrics `st.dataframe` + `st.bar_chart` per
  metric colored by K + `failure_rows` per-query table + win/loss
  expanders with `query_type`-keyed explanations). `ConfigError` →
  warning + BM25-only degraded mode; other exceptions → named
  `st.error`, never `st.exception`.
- `highlight_terms` reuses the shared `tokenize`, so marks are exactly
  BM25's match set; whole-token lookarounds keep `json` from marking
  inside `jsonschema`.

### Boundary review (agent-run, pre-merge; checklist per skill)

- Lifecycle: private collections per instance; `add` embeds fully
  before `collection.add` (no partial index on API failure);
  `cache_resource` does not cache exceptions → retry is clean.
- Sanitized boundary: content escaped before `<mark>` injection;
  `unsafe_allow_html` only on the escaped wrapper.
- K-cutoff: `failure_rows` normalizes `rank > k` → `None` before
  classifying — table and winner label can't disagree.
- Accepted notes (not fixed): query token `amp`/`lt` can mark inside
  escaped entities (cosmetic); malformed eval entry missing `id`/
  `query` surfaces as raw `KeyError` → `Benchmark failed: 'id'`
  (eval file is ours).

### Browser QA (agent-driven, Devin browser tools; no terminal)

- Exact query (`maxRequestsPerSocket`): BM25 #1 `corpus/Server.md`
  @ 21.1 in 5.9 ms; dense @ 547 ms — latency contrast visible.
- Conceptual query (q11 shutdown): dense retrieved `corpus/Lifecycle.md`
  at rank 2 under structure-aware; BM25 missed it top-5 under both
  chunkings (consistent with M4 hit@5 = 0.95 residual).
- Strategy selector rebuilds both engines; 114 `<mark>` nodes rendered
  in expanded results; header paths shown per hit.
- Run Benchmark: `st.status` showed per-config progress; 12-row table
  matches M4 figures; 10 chart canvases; failure panel — Dense wins 11
  (all 6 conceptual + 4 exact), BM25 wins 0, rest ties/misses. 0 is
  expected: winner needs a strictly better rank, and dense ties or
  beats BM25 on every easy exact query. No tracebacks in the DOM.

### Bugs

- **AppTest path resolution (own bug, caught by suite):**
  `AppTest.from_file("src/app.py")` → `FileNotFoundError` —
  AppTest resolves relative paths against the *calling test file*, not
  CWD. Root cause: wrong base-dir assumption. Fixed in the same commit
  (`APP_PATH = Path(__file__).resolve().parent.parent / "src/app.py"`).
- **Process deviation (own, minor):** ran `.venv/bin/python` probes
  and one `pytest` invocation during verification instead of handing
  them to the user; flagged, commands were read-only and reproduced.

### Independent review (`code-review` skill — two parallel axes, same model family)

- **Standards reported two "hard violations" — both verified FALSE.**
  Claim: `monkeypatch.setattr("src.indexer.validate_config")` /
  `src.benchmarker.load_documents` are dead patches because app.py
  uses `from`-imports. In fact AppTest execs `src/app.py` fresh at
  `.run()` — after the patches land — so the `from`-imports bind the
  patched names. Empirical: the suite was green on an env with a real
  `OPENAI_API_KEY` (an unpatched `validate_config` would succeed and
  render no warning → red) and ran in 1.7 s (a real-corpus BM25 build
  would take seconds). No change.
- **Review fix 1 — highlight entity artifact (spec axis):** a query
  token like `amp` could match inside escaped entities (`&amp;`).
  `highlight_terms` now marks on raw text and escapes each segment —
  same observable output, no entity matches. Fixed `d1a1737`.
- **Review fix 2 — `kind: str` → `Literal["bm25", "dense"]`**
  (standards axis, judgement call). Fixed `6ee18a0`.
- **Accepted judgement calls:** `rows: list[dict]` (no `MetricRow` —
  scope), strategy params shared-by-convention across app/benchmarker,
  `classify_outcome` = BM25 vs best-of-dense (per-config ranks stay
  visible in the table), `_explain` per-type boilerplate (minimal
  reading of "explanation of why"), `p50/p95` latency is the §4 Step 2
  mandated form.

### Escaped defects

- None. R7 was a known M4 open note verified and fixed in M5 —
  logged by origin (indexer/baseline). The entity-highlight and
  `kind`-typing findings were caught before merge — pre-merge
  findings, not escapes.

</details>

## M6: Packaging + README

<details>
<summary>M6 log — dep prune, Docker + Streamlit Cloud packaging, README</summary>

### Prompts

1. Milestone prompt (verbatim — devin/swe-2-high):
   <details>
   <summary>prompt</summary>

   > implement m6. Note: I'll take screenshots to update what the app
   > looks like in readme

   </details>

   Deploy-path answer (verbatim): `implement both` — Dockerfile +
   `docker-compose.yml` AND Streamlit Community Cloud readiness. The
   single-select answer was first "B" (Docker), then widened.

### Raw output / audit notes

- Dep prune (pre-packaging per work plan): import scan of `src/` +
  `tests/` confirmed `fastapi`, `uvicorn`, `sentence-transformers`,
  `pytest-asyncio` unused (no async tests anywhere) → removed from
  `dependencies` along with the `asyncio_default_fixture_loop_scope`
  ini key that only existed for the plugin. Drops the torch/
  sentence-transformers tree before requirements export. `description`
  set to a real string.
- Streamlit Cloud facts verified against current docs (context7): deps
  install from `requirements.txt`/`packages.txt`, not uv/pyproject →
  committed `requirements.txt` generated by `uv export --locked`.
  Secrets surface via `st.secrets`, not necessarily `os.environ` →
  `_load_streamlit_secrets()` bridges only `OPENAI_API_KEY`/
  `EMBEDDING_MODEL` into env before `validate_config()`, so env vars
  stay the single config seam; no `secrets.toml` → no-op, `.env` stays
  the local source. Cloud puts the script's dir on `sys.path`, not
  repo root → 3-line `sys.path` bootstrap before `from src.*` imports.
- Docker (Option B): `Dockerfile` on `ghcr.io/astral-sh/uv` py3.13-slim
  (`uv sync --locked`; `src/` copied before sync — the project itself is
  installed via uv_build); `docker-compose.yml` injects `.env` via
  `env_file` at runtime; `.dockerignore` keeps `.env`/`.git`/`.venv`
  out of the build context. Root-anchored `*.md`/`docs/` exclusions
  trim context only — `corpus/**/*.md` still ships.
- Boundary review (pre-verify): `env_file: .env` would hard-fail
  `docker compose up` when `.env` is absent, contradicting the app's
  BM25-only degraded mode → switched to long syntax with
  `required: false` (compose v2.24+). Secrets boundary clean: `.env`
  never in build context; `st.secrets` bridge falls through to env with
  the named `ConfigError` path intact; `sys.path` shim inserts root at
  position 0 so repo `src` can't be shadowed.
- `README.md` written per §7: Mermaid architecture flowchart, uv
  setup, corpus + eval-dataset notes (15 files / ~11.2k lines, 20
  queries, `doc`+`header_path` truth), 12-row empirical table from the
  post-review-fixes real run, 2-paragraph reflection, run commands,
  audit summary, both deploy sections, screenshot placeholders
  (`docs/screenshots/`, user-supplied). Mermaid v1 had a node/subgraph
  id conflict (edge to `chunkers` before its `subgraph` declaration) —
  rewritten to the spec's literal chain with edges only on real nodes;
  explicit `base` theme variables added for dark-mode legibility.

### Verification (user-run)

- `uv sync`: resolved 109; uninstalled 18 — the whole torch/
  transformers/sentence-transformers/scipy/sklearn tree plus fastapi/
  uvicorn/pytest-asyncio. `uv run pytest -v`: **38 passed** (plugin
  list confirms pytest-asyncio gone; no leftover ini warning).
- `uv export --locked --format requirements-txt`: generated, hashed,
  lockfile-consistent.
- `uv run streamlit run src/app.py`: app served on :8501. Observed
  warning, not error: `use_container_width` deprecated by streamlit
  (removal "after 2025-12-31") — pinned streamlit 1.68 unaffected;
  flagged, out of M6 scope.
- `uv run python -m src.benchmarker` re-run: quality metrics identical
  to the logged post-review-fixes run; latencies moved (dense p50
  200–305 ms, p95 277–1207 ms — warmup hypothesis holds). README table
  updated to the fresh figures.
- `docker compose up --build -d`: first attempt failed in-image (see
  Bugs); after the `COPY README.md` fix the build completed (233 s,
  13/13) and the container serves — `localhost:8501/healthz` and `/`
  both HTTP 200.

### Bugs

- **Docker build failure (own bug, caught by `docker compose build`):**
  `uv sync` in-image failed with `uv_build.build_editable`:
  `failed to open file /app/README.md`. Evidence: build log step 5/7.
  Root cause: `readme = "README.md"` in pyproject makes the file a
  build input, but the Dockerfile never COPYed it — `.dockerignore`'s
  `!README.md` negation kept it in context yet nothing consumed it.
  Fix: `COPY README.md ./` alongside the manifests → build then passed.
- **`n_tokens` inflated on fixed chunks (own bug, caught by the new
  test):** spec-compliance audit added `n_tokens` chunk metadata;
  first impl used `len(window)` → `assert 16 == 13` on the red→green
  run. Root cause: `FixedSizeChunker` tokenizes line-by-line (to map
  tokens→lines), so BPE can't merge across `\n` — a window's token
  count exceeds the content's own optimal encoding. `n_tokens` must
  describe the chunk content an embedder actually sees →
  `len(enc.encode(content))`, matching `StructureAwareChunker`.
  Fixed `9c01336`.

### Independent review (`code-review` skill — two parallel axes)

- **Standards:** flagged hard-coded `DEFAULT_EMBEDDING_MODEL` (pre-existing
  since M2, env-overridable, documented — the deliberate design; accept)
  and `pytest` in runtime deps shipping into image + requirements.txt.
  Judgement calls accepted: broad `except` in the secrets bridge (still
  funnels to named `ConfigError`), per-call `get_encoding` (tiktoken
  caches), `encode(content)` at two sites (same semantic, different
  inputs).
- **Spec:** Python 3.13 satisfies "3.11+" (M1 lock); TODO placeholders
  are M7 scope; `-e .` in requirements.txt means a `uv_build` build step
  on Cloud — works but fragile.
- **Review fixes:** `pytest` → `[dependency-groups] dev` + Dockerfile
  `uv sync --no-dev` (image and Cloud install drop the test tool);
  `requirements.txt` re-exported with `--no-emit-project --no-dev`
  (Cloud needs no build step — `sys.path` shim covers `src` imports);
  README documents the Compose ≥ v2.24 floor for `env_file.required`.
- Author email in pyproject flagged again — pre-existing, logged in M1.

### Escaped defects

- **Dashboard x-axis labels rendered vertically** · `src/app.py` · found
  post-merge during README screenshot capture: `st.bar_chart` (Vega-Lite)
  auto-rotates long category names like `Dense (structure-aware)` to a
  90° angle and exposes no `labelAngle`; fixed with `horizontal=True`
  on the `readme` branch.
- The README.md build failure, `n_tokens` inflation bug, and review
  findings were all caught during M6, before DoD.

</details>
