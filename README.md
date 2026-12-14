# Semantic Search Benchmarker

End-to-end semantic document search engine and empirical retrieval
benchmarker. Markdown technical docs are chunked two ways (fixed-size vs.
structure-aware), indexed in parallel (dense vectors in ChromaDB + sparse
BM25), and compared through a Streamlit workbench that runs live
side-by-side searches and an automated IR evaluation harness
(Hit Rate@K, Recall@K, MRR@K, p50/p95 latency).

## Screenshots

| Exact query (fixed-256) | Conceptual query (structure-aware) |
|---|---|
| ![`maxRequestsPerSocket`: BM25 and dense both rank corpus/Server.md first — BM25 in ~29 ms vs dense ~450 ms](docs/screenshots/exact-fixed-256.png) | ![Paraphrased query: dense retrieves corpus/Lifecycle.md at rank 2 while BM25 returns five off-target docs](docs/screenshots/conceptual-structure-aware.png) |

| Benchmark results table | Metric charts | Failure analysis |
|---|---|---|
| ![Full 12-row benchmark table — Hit Rate@K, Recall@K, MRR@K, p50/p95 latency across all four configs](docs/screenshots/dashboard.png) | ![Hit Rate@K, MRR@K, and p50 latency per config — BM25 ~0.65 hit rate vs dense 0.95–1.00](docs/screenshots/graphs.png) | ![Per-query rank table across all four configs — dense wins 11, BM25 wins 0](docs/screenshots/failures.png) |

## Architecture

```mermaid
%%{init: {'theme':'base','themeVariables':{'background':'#ffffff','primaryColor':'#eaf2fb','primaryTextColor':'#1a1a1a','primaryBorderColor':'#3b5b7e','lineColor':'#3b5b7e','clusterBkg':'#f4f7fb','clusterBorder':'#9db4cc'}}}%%
flowchart LR
    docs["Technical docs<br/>corpus/**/*.md"] --> fixed
    docs --> struct
    subgraph chunkers["Chunking engines"]
        direction TB
        fixed["FixedSizeChunker<br/>256 / 1024 tokens + overlap"]
        struct["StructureAwareChunker<br/>headers · intact code fences"]
    end
    fixed --> chunks["DocumentChunk<br/>header_path + line span"]
    struct --> chunks
    chunks --> dense["DenseIndex · ChromaDB<br/>normalized vectors, cosine"]
    chunks --> bm25["BM25Index · BM25Okapi<br/>shared tokenizer"]
    dense --> engine["Unified query engine<br/>SearchEngine top-K"]
    bm25 --> engine
    engine --> bench["Benchmark evaluator<br/>Hit Rate@K · Recall@K · MRR@K"]
    evalq["eval_queries.json<br/>doc + header_path truth"] --> bench
    engine --> ui["SearchWorkbench<br/>Streamlit UI"]
    bench --> ui
```

Invariants: embeddings are normalized to unit length and ranked by cosine
similarity; one shared tokenizer is used identically at corpus ingestion
and query time; ground truth maps to `doc` + `header_path` (never chunk
array indices); `StructureAwareChunker` never splits a code fence;
`MRR@K` contributes `0.0` on a miss.

## Setup

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/laurieroy/semantic-search-benchmarker.git
cd semantic-search-benchmarker
uv sync
cp .env.example .env   # then set OPENAI_API_KEY in .env
```

`OPENAI_API_KEY` is required for dense retrieval and the benchmark.
`EMBEDDING_MODEL` is optional (default `text-embedding-3-small`).

## Run

```bash
uv run streamlit run src/app.py        # SearchWorkbench UI
uv run pytest -v                       # QA test suite
uv run python -m src.benchmarker       # print the benchmark table
```

## Deploy

### Docker

```bash
docker compose up --build              # → http://localhost:8501
```

The image installs locked runtime deps via `uv sync --locked --no-dev`;
`.env` is injected at runtime through `env_file` and is excluded from the
image by `.dockerignore`. Requires Docker Compose v2.24+ (for
`env_file.required`).

### Streamlit Community Cloud

`requirements.txt` is generated from the lockfile for Cloud installs —
regenerate after dependency changes:

```bash
uv export --locked --format requirements-txt --no-emit-project --no-dev -o requirements.txt
```

Deploy steps: push this repo to GitHub → [share.streamlit.io](https://share.streamlit.io)
→ New app → select the repo, `main`, and `src/app.py` → Advanced settings
→ Python 3.13 → App settings → Secrets, add:

```toml
OPENAI_API_KEY = "..."
# EMBEDDING_MODEL = "text-embedding-3-small"  # optional
```

Secrets are bridged into the environment at startup, so the same
`validate_config()` path runs locally and in the cloud.

**Live URL:** https://semantic-search-benchmarker-95zufmdbtyhjwoxqnb5a57.streamlit.app/

## Corpus & evaluation dataset

- **Corpus** (`corpus/`, 15 Markdown files, ~11,200 lines): Fastify
  reference docs (`Server`, `Routes`, `Lifecycle`, `Hooks`, `Decorators`,
  `Encapsulation`, `Errors`) plus a `corpus/pydantic/` subtree of pydantic
  v2 docs (`models`, `fields`, `validators`, `serialization`, `errors`,
  `json`, `config`, `strict_mode`). Ingestion globs `corpus/**/*.md`.
- **Eval set** (`data/eval_queries.json`): 20 labeled queries — 10 exact
  (identifiers such as `maxRequestsPerSocket`, `__proto__`,
  `field_validator`) and 10 conceptual paraphrases with zero keyword
  overlap. Ground truth is `doc` + full `header_path`, resolved to the
  section's line span; a chunk counts as relevant iff its line range
  intersects that span. Labels never reference chunk indices, so they
  survive re-chunking at any size.

## Benchmark findings

Latest real run (`uv run python -m src.benchmarker`, 20 queries):

| config | K | hit | recall | mrr | p50 ms | p95 ms |
|---|---|---|---|---|---|---|
| BM25 (fixed-256) | 3 | 0.65 | 0.39 | 0.53 | 0.5 | 0.7 |
| BM25 (fixed-256) | 5 | 0.65 | 0.39 | 0.53 | 0.5 | 0.7 |
| BM25 (fixed-256) | 10 | 0.70 | 0.48 | 0.54 | 0.5 | 0.7 |
| Dense (fixed-256) | 3 | 0.90 | 0.58 | 0.82 | 305.4 | 1206.8 |
| Dense (fixed-256) | 5 | 0.95 | 0.62 | 0.83 | 305.4 | 1206.8 |
| Dense (fixed-256) | 10 | 1.00 | 0.81 | 0.83 | 305.4 | 1206.8 |
| Dense (fixed-1024) | 3 | 0.90 | 0.80 | 0.82 | 203.8 | 316.2 |
| Dense (fixed-1024) | 5 | 0.95 | 0.90 | 0.83 | 203.8 | 316.2 |
| Dense (fixed-1024) | 10 | 1.00 | 0.98 | 0.83 | 203.8 | 316.2 |
| Dense (structure) | 3 | 0.95 | 0.93 | 0.79 | 200.0 | 276.6 |
| Dense (structure) | 5 | 1.00 | 0.97 | 0.80 | 200.0 | 276.6 |
| Dense (structure) | 10 | 1.00 | 0.97 | 0.80 | 200.0 | 276.6 |

Dense retrieval dominated this eval set — it tied or beat BM25 on every
query class, including the exact-identifier lookups that are supposed to
be lexical territory (hit@5 0.95–1.00 vs 0.65). Modern embeddings encode
rare tokens well enough that BM25's edge shrank to what it's always been
best at: cost. Its p50 is ~0.4 ms against ~200 ms for dense — roughly
500× cheaper per query, with no API key and no network. That keeps it
useful as a degraded mode, which is exactly how the UI treats it when
`OPENAI_API_KEY` is absent.

Chunking strategy mattered more than chunk size. Structure-aware chunking
reached hit@5 1.00 and recall@5 0.97: keeping whole sections intact gives
the embedder coherent context, while fixed-256 slices it arbitrarily and
paid for it in coverage (recall@5 0.62). Fixed-256's MRR stayed
competitive (0.83 vs 0.80) — when a small chunk does hit, the precise
fragment ranks first — but it misses more often. Dense p95 latency swings
between ~280 ms and ~1.2 s across runs and configs; the pattern is
consistent with API warmup on the first-embedded config rather than a
chunk-size effect, though that remains an unmeasured hypothesis. The
engineering call: default to structure-aware dense retrieval for
technical docs, keep BM25 as the near-free fallback.

## AI audit log summary

Full detail in [`ai_prompt_log.md`](ai_prompt_log.md) — verbatim prompts,
raw outputs, audit findings, fix commits.

- **Baseline** (single-pass generation, tagged `baseline`): chunkers,
  dual indexes, unified search, benchmarker — ran end-to-end first try.
- **Cross-model audit** found 4 fixes (F1–F4) + 2 accepted: BM25
  tokenizer *deleted* punctuation, merging compound identifiers
  (`server.maxRequestsPerSocket` → one unmatchable token); unresolved
  ground-truth labels silently scored as retrieval misses; no env-var
  validation; BM25 returned zero-score chunks as hits.
- **QA suite** (28 tests, red-first) + one-commit-per-fix hardening.
- **Independent review** found R1–R9 — incl. a vacuous code-fence test,
  snake_case identifiers dissolved by the F1 fix, unstable BM25 ties,
  and multi-token characters split at chunk edges — all fixed pre-merge.
- **UI milestone** verified ephemeral ChromaDB clients share one
  in-process system (same-named collections leaked chunks) → every
  `DenseIndex` now owns a private collection.

## Project layout

```text
├── corpus/                  # Fastify + pydantic markdown docs
├── data/eval_queries.json   # 20 labeled queries (doc + header_path)
├── src/
│   ├── chunking.py          # FixedSizeChunker, StructureAwareChunker
│   ├── indexer.py           # DenseIndex (ChromaDB), BM25Index, tokenize
│   ├── search.py            # SearchEngine, SearchResult
│   ├── benchmarker.py       # metrics + run_benchmark
│   └── app.py               # Streamlit SearchWorkbench
├── tests/                   # chunking, retrieval, benchmark, app tests
├── Dockerfile, docker-compose.yml, .dockerignore
├── requirements.txt         # generated for Streamlit Community Cloud
└── ai_prompt_log.md         # prompts, raw output, audit findings, fixes
```

---

*Built by AI, directed by Laurette Roy — AD331, North Seattle College, Fall 2026.*
