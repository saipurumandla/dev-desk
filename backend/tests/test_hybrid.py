import pytest
from app.models.chunk import Chunk
from app.retrieve.bm25_index import bm25_search, tokenize
from app.retrieve.hybrid import reciprocal_rank_fusion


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


def _scored(idx: int, score: float) -> Chunk:
    return Chunk(id=f"id{idx}", text=f"text {idx}", source="f.txt", chunk_idx=idx, score=score, vector_score=score)


def test_rrf_combines_both_lists():
    vec = [_scored(0, 0.9), _scored(1, 0.8)]
    bm = [_scored(1, 5.0), _scored(2, 3.0)]
    fused = reciprocal_rank_fusion(vec, bm)
    ids = [c.id for c in fused]
    assert "id0" in ids and "id1" in ids and "id2" in ids


def test_rrf_promotes_overlap():
    vec = [_scored(0, 0.9), _scored(1, 0.8), _scored(2, 0.7)]
    bm  = [_scored(1, 5.0), _scored(0, 4.0), _scored(3, 3.0)]
    fused = reciprocal_rank_fusion(vec, bm)
    assert fused[0].id in ("id0", "id1")


def test_rrf_score_set_on_results():
    vec = [_scored(0, 0.9)]
    bm  = [_scored(0, 2.0)]
    fused = reciprocal_rank_fusion(vec, bm)
    assert fused[0].score is not None
    assert fused[0].vector_score is not None


def test_rrf_empty_inputs():
    assert reciprocal_rank_fusion([], []) == []
