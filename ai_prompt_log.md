# AI Prompt Log

Model used (self-reported): devin/fusion — scaffold + corpus, Dec 2, 9;
devin/swe-2-high — config, docs + eval queries, Dec 12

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
