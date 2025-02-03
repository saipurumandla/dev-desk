import pytest
from app.models.chunk import Chunk
from app.retrieve.bm25_index import bm25_search, tokenize


def _chunk(idx: int, text: str) -> Chunk:
    return Chunk(id=f"id{idx}", text=text, source="doc.txt", chunk_idx=idx, score=None)


def test_tokenize_lowercases():
    assert tokenize("Hello World") == ["hello", "world"]


def test_tokenize_strips_punctuation():
    assert "error" in tokenize("ERROR: connection failed.")


def test_bm25_returns_top_k():
    chunks = [_chunk(i, f"word{i} text about fastapi") for i in range(10)]
    results = bm25_search("fastapi", chunks, top_k=3)
    assert len(results) == 3


def test_bm25_scores_set():
    chunks = [_chunk(0, "chromadb vector store"), _chunk(1, "bm25 keyword search")]
    results = bm25_search("keyword", chunks, top_k=2)
    assert all(c.bm25_score is not None for c in results)


def test_bm25_ranks_relevant_higher():
    chunks = [
        _chunk(0, "unrelated text about cats"),
        _chunk(1, "error code 404 not found"),
        _chunk(2, "another unrelated paragraph"),
    ]
    results = bm25_search("error 404", chunks, top_k=3)
    assert results[0].id == "id1"


def test_bm25_empty_chunks():
    assert bm25_search("query", [], top_k=5) == []
