# Assignment: Semantic Document Search Engine & Empirical Retrieval Benchmarking
Due: Sun Nov 1, 2026 11:59pm
## 1. Overview

In enterprise search and Retrieval-Augmented Generation (RAG), engineers frequently assume that high-dimensional dense vector embeddings universally outperform traditional lexical keyword search. In reality, production search is governed by trade-offs: lexical matching (e.g., BM25) excels at exact identifier lookup, API parameters, and domain-specific acronyms, whereas semantic vector search (ANN) captures conceptual intent and paraphrasing at the cost of higher latency and index overhead.

Furthermore, retrieval quality is heavily dependent on chunking strategy. Fixed-character chunking splits critical context across arbitrary token boundaries, whereas structure-aware or dynamic semantic chunking preserves antecedent references and cohesive units of technical thought.

In this assignment, you will build an end-to-end semantic document search engine. You will ingest complex technical documentation, evaluate dynamic vs. fixed chunking strategies, generate dense vector embeddings, index them in an in-memory or embedded vector store, and construct an automated evaluation harness to benchmark retrieval recall, Hit Rate@K, and MRR (Mean Reciprocal Rank) against a BM25 lexical baseline.

## 2. Objective

By completing this assignment, you will:

1. Build a modular technical documentation ingestion pipeline that parses Markdown/HTML technical specifications and implements multiple chunking strategies:
   * Fixed-size chunking (e.g., 256 vs. 512 vs. 1024 tokens with overlap).
   * Structure-aware / Header-based splitting (preserving code blocks and markdown section hierarchies).
2. Generate and store dense embeddings using an embedded/local vector database (e.g., ChromaDB, Qdrant, LanceDB, or FAISS) paired with a standard embedding model (OpenAI `text-embedding-3-small`, HuggingFace `all-MiniLM-L6-v2`, or BGE).
3. Implement an automated information retrieval (IR) benchmarking harness comparing Dense Vector Search against Sparse Lexical Search (BM25) across a curated evaluation dataset of technical queries with labeled ground-truth chunks.
4. Compute quantitative evaluation metrics: Hit Rate@K, Recall@K, Mean Reciprocal Rank (MRR@K), and query execution latency (ms).
5. Practice human-in-the-loop AI engineering: Generate the baseline search engine and benchmark harness using an AI coding assistant, conduct a line-by-line audit for data leakage and vector normalization flaws, execute an automated QA test suite, and present your findings via an interactive dashboard and video walkthrough.

## 3. Context

Suppose your engineering team is building an internal search tool for a complex technical codebase and system architecture documentation (e.g., Kubernetes API reference, Fastify documentation, or AWS architecture whitepapers).

Users submit two distinct classes of queries:

* **Lexical / Entity-Exact Queries:** `"What is the default value of maxUnavailable in RollingUpdateDeployment?"` or `"Error: ECONNRESET in pooled connection."`
* **Semantic / Conceptual Queries:** `"How do I ensure zero-downtime rolling upgrades during heavy traffic?"` or `"Preventing network socket starvation in client pools."`

A naive search engine running only dense vector search with arbitrary 1000-token chunks will dilute specific configuration flags, leading to low precision on exact queries. Conversely, a pure keyword search engine will fail when users describe concepts using synonyms or natural phrasing.

Your deliverable is a functional search engine and empirical evaluation workbench (`SearchWorkbench`) that proves, via data-driven metrics, which chunk size, indexing method, and retrieval strategy delivers optimal recall and ranking quality for technical documentation.

## 4. Steps

### Step 1: Environment Setup & Project Layout

1. Initialize your project environment using `uv` or `poetry`:

```bash
uv init semantic-search-benchmarker
cd semantic-search-benchmarker
uv python pin 3.11
uv add pydantic chromadb rank-bm25 openai tiktoken sentence-transformers numpy pandas fastapi uvicorn python-dotenv pytest pytest-asyncio streamlit
```

2. Establish a modular repository architecture:

```text
semantic-search-benchmarker/
├── pyproject.toml
├── .env.example
├── .gitignore
├── README.md
├── ai_prompt_log.md
├── corpus/                     # Source technical documentation (Markdown/HTML)
│   └── api_spec_sample.md
├── data/
│   └── eval_queries.json       # Labeled queries + ground truth chunk IDs
├── src/
│   ├── __init__.py
│   ├── chunking.py             # Fixed vs. structural chunking logic
│   ├── indexer.py              # Dense (Chroma/FAISS) and Sparse (BM25) indices
│   ├── search.py               # Unified search interface
│   ├── benchmarker.py          # Metric calculation (Hit Rate, Recall, MRR)
│   └── app.py                  # Interactive search & benchmark dashboard
└── tests/
    ├── __init__.py
    ├── test_chunking.py        # Boundary & overlap validation tests
    ├── test_retrieval.py       # Deterministic search & score tests
    └── test_benchmarks.py      # Metric computation assertions
```

3. Prepare a source documentation corpus in `/corpus` (at least 20–30 pages of dense technical text, such as open-source API documentation, database architecture manuals, or networking guides).
4. Create an evaluation dataset in `data/eval_queries.json` containing at least 15 technical queries (a mix of exact-keyword and conceptual queries) with their corresponding ground-truth section/chunk IDs.

### Step 2: Use AI to Create the Initial Draft

Prompt an AI coding assistant (Cursor, Claude Code, ChatGPT, or Copilot) to generate the core ingestion, chunking, dual-indexing, and benchmarking engine.

**Sample Initial Prompt for Students to Copy & Adapt:**

````text
You are a Staff Information Retrieval and Search Engineer. I need a modular Python 3.11+ semantic search and evaluation pipeline that indexes technical Markdown documentation, evaluates multiple chunking strategies, and benchmarks dense vector retrieval against BM25 keyword search.

Requirements:

Ingestion & Chunking (src/chunking.py):
   - Implement `FixedSizeChunker(chunk_size: int, chunk_overlap: int)` that splits text on whitespace/tokens using `tiktoken`.
   - Implement `StructureAwareChunker()` that splits on Markdown headers (#, ##, ###) while preserving code blocks (```) intact inside their parent sections.
   - Each chunk must be a Pydantic model `DocumentChunk` with: chunk_id (str), content (str), metadata (dict with header hierarchy, line numbers), and parent_doc (str).

Dual Indexing (src/indexer.py):
   - Dense Vector Store: Use ChromaDB (or LanceDB/FAISS) to embed and store chunks using OpenAI's `text-embedding-3-small` or HuggingFace `all-MiniLM-L6-v2`. Normalize embeddings to unit length for cosine distance.
   - Sparse Keyword Index: Use `rank_bm25.BM25Okapi` with tokenized, lower-cased, punctuation-stripped text.

Benchmark Engine (src/benchmarker.py):
   - Ingest an evaluation dataset `eval_queries.json` with queries and target ground-truth chunk_ids or source header names.
   - Implement retrieval evaluation computing:
     - Hit Rate@K (fraction of queries where target chunk appears in top-K)
     - Recall@K
     - Mean Reciprocal Rank (MRR@K = average of 1 / rank of first relevant chunk)
     - Latency (p50 and p95 query latency in milliseconds)
   - Benchmark 4 configurations across the same dataset:
     1. BM25 (Baseline)
     2. Dense Vector (Small Chunks: 256 tokens)
     3. Dense Vector (Large Chunks: 1024 tokens)
     4. Dense Vector (Structure-Aware Chunking)

Clean Code Standards:
   - Typed functions, clear docstrings, and decoupled search interfaces returning a standardized `SearchResult` model.

Provide production-grade, well-commented code split into `chunking.py`, `indexer.py`, and `benchmarker.py`.
````

### Step 3: Audit & Verify the AI Output

Do not blindly trust the generated code. You must conduct a thorough code audit and record all bugs, architectural compromises, and mathematical errors in `ai_prompt_log.md`. Specifically inspect:

* **Information / Data Leakage in Ground-Truth Mapping:** Did the AI define ground-truth IDs based on a specific chunk index that breaks when chunk sizes change? (Ground-truth evaluation queries must be mapped to semantic section titles or unique source text spans, not arbitrary chunk array indices).
* **Cosine Distance vs. Cosine Similarity Inversion:** Did the AI confuse distance with similarity in vector lookups (e.g., treating a lower L2 or cosine distance as a lower relevance score, returning inverted rankings)?
* **BM25 Tokenization Asymmetry:** Did the AI tokenize BM25 queries differently from corpus documents (e.g., stripping punctuation and casing during ingestion but feeding raw casing during query time)?
* **Code Block Slicing in Naive Chunkers:** Did the fixed-token chunker split code fences in half (leaving unclosed ` ``` ` syntax blocks across chunks), corrupting code snippet semantics?
* **MRR Calculation Math Error:** Did the benchmark function award points when a chunk was retrieved outside top-K, or divide by zero when no relevant item was found? (MRR for a missed query must be 0.0).

### Step 4: Build the Interactive Web Interface

Build an interactive dashboard using Streamlit (or FastAPI + HTML/Chart.js) featuring two primary modes:

* **Live Search Comparator:**
  * A search bar allowing users to enter a technical query and set K (e.g., K=5).
  * A side-by-side view rendering the top-K results from BM25 Keyword Search vs. Dense Vector Search.
  * Score readouts (BM25 lexical score vs. vector cosine similarity) and highlighted matching terms.
* **Benchmark & Evaluation Dashboard:**
  * A "Run Benchmark" button that runs the evaluation suite over `data/eval_queries.json`.
  * A dynamic comparison table and bar chart displaying:
    * Hit Rate@K (e.g., K=3,5,10)
    * MRR@K
    * Average Query Latency (ms)
    * Chunking strategy comparisons (256 tokens vs. 1024 tokens vs. Structure-Aware)
  * A failure analysis panel highlighting queries where BM25 beat dense retrieval (and vice versa) with an explanation of why.

### Step 5: Execute Structured Web Project QA Test Suite

Under the `/tests` directory, create and execute an automated test suite verifying search integrity and evaluation mechanics:

* `tests/test_chunking.py`:
  * **Test 1 — Chunk Overlap Integrity:** Assert that consecutive fixed chunks contain the exact configured token overlap without character drops.
  * **Test 2 — Markdown Code Fence Preservation:** Assert that code blocks enclosed in ` ``` ` are not severed by the structure-aware chunker.
* `tests/test_retrieval.py`:
  * **Test 3 — Exact Match Keyword Retrieval:** Assert that a rare technical identifier (e.g., `CUSTOM_CONFIG_FLAG_XYZ`) is retrieved as Rank 1 by BM25.
  * **Test 4 — Synonym / Paraphrase Retrieval:** Assert that a conceptual query containing zero exact keywords from the source text is successfully retrieved in top-K by Dense Vector Search.
* `tests/test_benchmarks.py`:
  * **Test 5 — Metric Math Assertions:** Feed a deterministic mock ranking ($[R_1, R_2, \dots]$) with known ground truth and assert that Hit Rate and MRR functions compute mathematically correct values (verifying handling of missed ranks and ties).

### Step 6: Deployment & Packaging

Make your application verifiable and deployable:

* **Option A (Hosted Cloud App):** Deploy to Streamlit Community Cloud, Hugging Face Spaces, Render, or Railway with vector database dependencies and environment variables configured.
* **Option B (Containerized Demo):** If using local embedding models or offline vector stores that exceed cloud free tiers, provide a complete `Dockerfile` and `docker-compose.yml`, proving end-to-end functionality in your video submission.

## 5. Video Demonstration Requirements (5:00 to 7:00 Minutes Strictly Timed)

Record a screen-share walkthrough with simultaneous webcam feed (using Loom, Zoom, OBS Studio, or Panopto) and upload it as an Unlisted or Public YouTube video.

* **Strict Timing:** 5:00 to 7:00 minutes. Videos under 5:00 lack technical depth; videos exceeding 7:00 will receive an automatic timing penalty.
* **Camera Requirement:** Your face must remain visible via webcam overlay throughout the recording.
* **Video Presentation Structure:**
  * **Architecture & Corpus Overview (~1:00):** Introduce your technical documentation corpus, explain the folder structure, and walk through the FixedSizeChunker vs. StructureAwareChunker implementations.
  * **AI Code Generation & Audit Walkthrough (~1:30):** Open `ai_prompt_log.md`. Show the prompt used to generate the baseline, walk through at least two concrete flaws (e.g., distance inversion, ground-truth indexing leaks, or split code blocks) present in the initial AI draft, and show the exact refactored code.
  * **Live Search Comparator Demo (~1:30):**
    * Execute an exact-keyword query in the UI. Show BM25 outperforming Dense Vector search on exact technical identifiers.
    * Execute a conceptual/paraphrased query. Show Dense Vector search retrieving the correct chunk where BM25 returns zero hits or irrelevant noise.
  * **Benchmark Dashboard & Metric Analysis (~1:30):**
    * Trigger the automated benchmark suite live in the UI.
    * Walk through the resulting comparison chart: explain why one chunk size achieved a higher Hit Rate or MRR than another, and discuss latency differences.
  * **QA Test Execution (~0:30):** Run `pytest -v` in the terminal, showing all chunking, retrieval, and metric math tests passing.

## 6. Deliverables & Submission Template

Submit the following template via the course learning management system:

```markdown
### Week 3 Hands-On Assignment Submission

* **Student Name:** [Your Name]
* **GitHub Repository URL:** https://github.com/[your-username]/semantic-search-benchmarker
* **Live Deployment URL (if applicable):** https://[your-app].streamlit.app (or Docker demo note)
* **YouTube Video Link:** https://youtu.be/[your-video-id] (Duration: MM:SS)
* **Documentation Corpus Selected:** [e.g., Kubernetes API Docs / Fastify Reference / PostgreSQL Internal Docs]
* **Embedding Model & Vector DB:** [e.g., text-embedding-3-small + ChromaDB]
* **Benchmark Summary:**
  - BM25 Baseline: Hit Rate@5 = [X.XX], MRR@5 = [X.XX]
  - Dense (Small Chunks - 256): Hit Rate@5 = [X.XX], MRR@5 = [X.XX]
  - Dense (Large Chunks - 1024): Hit Rate@5 = [X.XX], MRR@5 = [X.XX]
  - Dense (Structure-Aware): Hit Rate@5 = [X.XX], MRR@5 = [X.XX]
```

## 7. GitHub Repository README.md Requirements

Your repository must include a comprehensive `README.md` containing:

* **Project Architecture Diagram:** A Mermaid.js flowchart mapping: Technical Docs → Chunking Engines (Fixed vs. Structural) → Dual Indexing (ChromaDB + BM25) → Unified Query Engine → Benchmark Evaluator (Hit Rate / MRR).
* **Installation & Setup Instructions:** Clear steps using `uv` or `poetry` with Python 3.11+.
* **Corpus & Evaluation Dataset Description:** Documentation of the technical text corpus and how the ground-truth evaluation queries in `eval_queries.json` were constructed.
* **Empirical Benchmark Findings:** A Markdown table summarizing the Hit Rate@K, MRR@K, and latency (ms) across all evaluated chunk sizes and search strategies, with a 2-paragraph systems engineering reflection on the results.
* **Execution Commands:** Terminal commands to run the web UI and execute `pytest -v`.
* **AI Audit Log Summary:** Overview of the initial AI prompt generation and key refactoring decisions.

## 8. Grading Rubric (Total: 100 Points)

| Category | Criteria & Performance Indicators | Points |
|---|---|---|
| 1. Ingestion & Dynamic Chunking Architecture | Robust implementation of both fixed-size (with configurable overlap) and structure-aware chunking (preserving markdown headers and code blocks).<br>Clean metadata enrichment (headers, document hierarchy, token counts) on each chunk. | 20 pts |
| 2. Dual Indexing & Search Engine Mechanics | Correct implementation of both Dense Vector Search (Chroma/FAISS with normalized embeddings) and Sparse Keyword Search (BM25).<br>Accurate distance-to-similarity calculations and proper query tokenization alignment across both engines. | 20 pts |
| 3. Benchmark Engine & Information Retrieval Metrics | Mathematically rigorous implementation of Hit Rate@K, Recall@K, and MRR@K.<br>Comprehensive benchmark comparing at least 3 chunking configurations against the BM25 baseline over a valid evaluation dataset. | 20 pts |
| 4. AI Prompt Audit & Verification Log | Complete `ai_prompt_log.md` detailing the prompt used to generate the initial prototype.<br>Thorough technical audit identifying at least two legitimate bugs or edge-case oversights in the AI code, with clear before-and-after diffs. | 15 pts |
| 5. QA Test Suite & Search Integrity | Fully passing pytest test suite covering chunk boundary overlap, code fence preservation, exact keyword retrieval, semantic retrieval, and metric math. | 10 pts |
| 6. Interactive UI, Video Demonstration & Professionalism | Polished interactive UI featuring live side-by-side search comparison and dynamic benchmark visualization.<br>Professional 5:00 to 7:00 minute YouTube video with active webcam overlay, clearly demonstrating live searches, benchmark results, and test suite execution. | 15 pts |
| **Total** | | **100 pts** |
