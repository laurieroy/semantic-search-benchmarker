"""Deterministic retrieval tests — no API keys, no network calls."""

from types import SimpleNamespace

import pytest

from src.chunking import DocumentChunk
from src.indexer import BM25Index, DenseIndex


def _chunk(cid: str, text: str) -> DocumentChunk:
    return DocumentChunk(
        chunk_id=cid,
        content=text,
        metadata={
            "header_path": [],
            "start_line": 1,
            "end_line": 1,
            "strategy": "test",
        },
        parent_doc="doc.md",
    )


_BM25_CHUNKS = [
    _chunk("a", "Connection pooling keeps sockets alive between requests."),
    _chunk(
        "b",
        "See server.maxRequestsPerSocket for the per-socket request cap.",
    ),
    _chunk("c", "TLS certificates are rotated automatically on restart."),
]


def _bm25(chunks=None):
    idx = BM25Index()
    idx.add(chunks or _BM25_CHUNKS)
    return idx


def test_bm25_ranks_compound_identifier_first():
    idx = _bm25()
    hits = idx.query("what does maxRequestsPerSocket default to", k=3)
    assert hits[0][0].chunk_id == "b"


def test_bm25_ranks_rare_identifier_first():
    chunks = _BM25_CHUNKS + [
        _chunk("flag", "Set CUSTOM_CONFIG_FLAG_XYZ to enable the shim.")
    ]
    hits = _bm25(chunks).query("CUSTOM_CONFIG_FLAG_XYZ", k=3)
    assert hits[0][0].chunk_id == "flag"


def test_tokenize_keeps_snake_case_joined():
    from src.indexer import tokenize

    assert tokenize("Use `@field_validator`.") == ["use", "field_validator"]
    # Markdown _emphasis_ and dunder edges must not glue "_" onto words.
    assert tokenize("The _root context_ and __proto__") == [
        "the", "root", "context", "and", "proto",
    ]


def test_bm25_snake_case_identifier_beats_common_word_decoy():
    chunks = _BM25_CHUNKS + [
        _chunk("fv", "Use field_validator for a single field."),
        _chunk(
            "decoy",
            "Each field has a validator; the field validator checks every field.",
        ),
    ]
    hits = _bm25(chunks).query("field_validator", k=3)
    assert hits[0][0].chunk_id == "fv"


def test_bm25_tied_scores_keep_insertion_order():
    chunks = _BM25_CHUNKS + [
        _chunk("t1", "zeta marker text"),
        _chunk("t2", "zeta marker text"),
    ]
    hits = _bm25(chunks).query("zeta", k=2)
    assert hits[0][1] == hits[1][1]
    assert [c.chunk_id for c, _ in hits] == ["t1", "t2"]


def test_bm25_no_term_overlap_returns_empty():
    hits = _bm25().query("zzq qvqx nonexistent", k=3)
    assert hits == []


def test_bm25_tokenizer_symmetry_casing_and_punctuation():
    # The shared tokenizer must treat a backticked doc identifier and a
    # bare query token identically.
    chunks = _BM25_CHUNKS + [
        _chunk("hook", "Use the `onProtoPoisoning` hook for proto keys.")
    ]
    hits = _bm25(chunks).query("ONPROTOPOISONING behavior", k=2)
    assert hits[0][0].chunk_id == "hook"


class _FakeEmbeddings:
    """Records the real outgoing request and returns scripted vectors."""

    def __init__(self, vectors: dict[str, list[float]]):
        self._vectors = vectors
        self.requests: list[dict] = []

    def create(self, model, input):
        self.requests.append({"model": model, "input": list(input)})
        return SimpleNamespace(
            data=[SimpleNamespace(embedding=self._vectors[t]) for t in input]
        )


class _FakeOpenAI:
    def __init__(self, vectors):
        self.embeddings = _FakeEmbeddings(vectors)


def test_dense_paraphrase_retrieves_target_top_k(monkeypatch):
    monkeypatch.delenv("EMBEDDING_MODEL", raising=False)
    target = "you can get your money back by mailing the product to us"
    decoy_a = "rotate the tls certificate before restarting the server"
    decoy_b = "size the connection pool for concurrent socket load"
    query = "refund policy for returned purchases"

    vectors = {
        target: [0.90, 0.10, 0.0],
        decoy_a: [0.0, 0.95, 0.0],
        decoy_b: [0.0, 0.0, 0.98],
        query: [0.88, 0.12, 0.0],
    }
    fake = _FakeOpenAI(vectors)
    idx = DenseIndex(collection_name="t_paraphrase", openai_client=fake)
    chunks = [_chunk("refund", target), _chunk("tls", decoy_a), _chunk("pool", decoy_b)]
    idx.add(chunks)

    hits = idx.query(query, k=3)
    assert hits[0][0].chunk_id == "refund"
    # Similarity score: highest first, target close to 1.0 (catches
    # distance-vs-similarity inversion, which reports ~0.1 for the best hit).
    scores = [s for _, s in hits]
    assert scores == sorted(scores, reverse=True)
    assert hits[0][1] > 0.8
    # The fake captured the real outgoing request through embed().
    add_req = fake.embeddings.requests[0]
    assert add_req["model"] == "text-embedding-3-small"
    assert add_req["input"] == [c.content for c in chunks]


def test_dense_indexes_with_same_name_are_isolated():
    # R7: chromadb.Client() instances share one in-process ephemeral
    # system, so two DenseIndex objects with the same collection_name
    # would read each other's chunks — including ids missing from
    # self._chunks (KeyError) — unless each gets a private collection.
    idx_a = DenseIndex(
        collection_name="shared",
        openai_client=_FakeOpenAI({"alpha text": [1.0, 0.0], "qa": [0.9, 0.1]}),
    )
    idx_b = DenseIndex(
        collection_name="shared",
        openai_client=_FakeOpenAI({"beta text": [0.0, 1.0], "qb": [0.1, 0.9]}),
    )
    idx_a.add([_chunk("a1", "alpha text")])
    idx_b.add([_chunk("b1", "beta text")])
    assert [c.chunk_id for c, _ in idx_a.query("qa")] == ["a1"]
    assert [c.chunk_id for c, _ in idx_b.query("qb")] == ["b1"]


def test_embedding_model_env_is_stripped_in_outgoing_request(monkeypatch):
    monkeypatch.setenv("EMBEDDING_MODEL", "  text-embedding-3-small \n")
    fake = _FakeOpenAI({"hello": [1.0, 0.0]})
    DenseIndex(collection_name="t_strip", openai_client=fake).embed(["hello"])
    assert fake.embeddings.requests[0]["model"] == "text-embedding-3-small"


def test_validate_config_missing_api_key_raises(monkeypatch):
    from src.indexer import ConfigError, validate_config

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ConfigError, match="OPENAI_API_KEY"):
        validate_config()


def test_validate_config_blank_model_raises(monkeypatch):
    from src.indexer import ConfigError, validate_config

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("EMBEDDING_MODEL", "")
    with pytest.raises(ConfigError, match="EMBEDDING_MODEL"):
        validate_config()


def test_validate_config_ok(monkeypatch):
    from src.indexer import validate_config

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.delenv("EMBEDDING_MODEL", raising=False)
    validate_config()
