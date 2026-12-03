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
4. Create an evaluation dataset in `data/eval_queries.json` containing