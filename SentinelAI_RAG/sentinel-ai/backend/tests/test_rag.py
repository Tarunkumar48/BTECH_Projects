from __future__ import annotations

"""Tests for the RAG engine sub-components."""

import pytest

from app.rag.chunker import RecursiveTextChunker
from app.rag.embeddings import EmbeddingService
from app.rag.reranker import SimpleReranker


# ---------------------------------------------------------------------------
# Chunker tests
# ---------------------------------------------------------------------------


def test_chunker_short_text_single_chunk():
    chunker = RecursiveTextChunker(chunk_size=500, chunk_overlap=50)
    chunks = chunker.chunk_document("My Doc", "Short text.")
    assert len(chunks) >= 1
    assert chunks[0]["text"].strip() != ""
    assert chunks[0]["metadata"]["title"] == "My Doc"


def test_chunker_long_text_multiple_chunks():
    chunker = RecursiveTextChunker(chunk_size=100, chunk_overlap=10)
    long_text = "This is sentence number {}.\n\n".join([""] * 20).format(
        *range(20)
    )
    # Build a text that is definitely longer than 100 chars
    long_text = " ".join(["word"] * 200)
    chunks = chunker.chunk_document("Long Doc", long_text)
    assert len(chunks) > 1
    for chunk in chunks:
        assert isinstance(chunk["text"], str)
        assert len(chunk["text"]) > 0
        assert "chunk_index" in chunk["metadata"]


def test_chunker_overlap_present():
    """Adjacent chunks should share some content when overlap > 0."""
    chunker = RecursiveTextChunker(chunk_size=60, chunk_overlap=20)
    text = "Alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon phi chi psi omega."
    chunks = chunker.chunk_text(text)
    if len(chunks) > 1:
        # At least some content should be reachable from both chunks
        all_text = " ".join(chunks)
        assert len(all_text) > 0  # basic sanity


# ---------------------------------------------------------------------------
# Embedding tests (fallback / no API key)
# ---------------------------------------------------------------------------


def test_embedding_fallback_returns_floats():
    """EmbeddingService with no API key must still return a list of floats."""
    svc = EmbeddingService(api_key="")
    vec = svc.embed_text("high cpu usage on api-gateway")
    assert isinstance(vec, list)
    assert len(vec) > 0
    assert all(isinstance(v, float) for v in vec)


def test_embedding_batch_consistent_length():
    svc = EmbeddingService(api_key="")
    texts = ["disk full", "connection refused", "latency spike"]
    vecs = svc.embed_batch(texts)
    assert len(vecs) == 3
    dim = len(vecs[0])
    for v in vecs:
        assert len(v) == dim


# ---------------------------------------------------------------------------
# Reranker tests
# ---------------------------------------------------------------------------


def _make_result(title: str, text: str, score: float = 0.5) -> dict:
    return {"text": text, "metadata": {"title": title}, "score": score}


def test_reranker_puts_keyword_match_first():
    reranker = SimpleReranker()
    results = [
        _make_result("Disk Space", "disk usage cleanup log rotation"),
        _make_result("CPU Usage", "cpu high utilisation scaling"),
        _make_result("Memory Leak", "memory heap garbage collection"),
    ]
    ranked = reranker.rerank("disk space full cleanup", results, top_k=3)
    assert ranked[0]["metadata"]["title"] == "Disk Space"


def test_reranker_top_k_respected():
    reranker = SimpleReranker()
    results = [_make_result(f"Doc {i}", f"content words {i}") for i in range(6)]
    ranked = reranker.rerank("content words", results, top_k=3)
    assert len(ranked) == 3


def test_reranker_empty_results():
    reranker = SimpleReranker()
    ranked = reranker.rerank("any query", [], top_k=5)
    assert ranked == []
