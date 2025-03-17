import pytest
from unittest.mock import patch, MagicMock
from app.models.chunk import Chunk
from app.retrieve import reranker as reranker_module


def _chunk(idx: int, text: str) -> Chunk:
    return Chunk(id=f"id{idx}", text=text, source="f.txt", chunk_idx=idx, score=0.5, vector_score=0.5)


def _mock_encoder(scores: list[float]):
    enc = MagicMock()
    enc.predict.return_value = scores
    return enc


def test_rerank_empty():
    assert reranker_module.rerank("query", []) == []


def test_rerank_returns_top_k():
    chunks = [_chunk(i, f"text {i}") for i in range(10)]
    with patch.object(reranker_module, "_get_encoder", return_value=_mock_encoder(list(range(10)))):
        result = reranker_module.rerank("query", chunks, top_k=3)
    assert len(result) == 3


def test_rerank_orders_by_score():
    chunks = [_chunk(0, "low relevance"), _chunk(1, "high relevance"), _chunk(2, "medium")]
    scores = [0.1, 0.9, 0.5]
    with patch.object(reranker_module, "_get_encoder", return_value=_mock_encoder(scores)):
        result = reranker_module.rerank("query", chunks, top_k=3)
    assert result[0].id == "id1"
    assert result[1].id == "id2"
    assert result[2].id == "id0"


def test_rerank_sets_rerank_score():
    chunks = [_chunk(0, "text")]
    with patch.object(reranker_module, "_get_encoder", return_value=_mock_encoder([0.75])):
        result = reranker_module.rerank("query", chunks, top_k=1)
    assert result[0].rerank_score == pytest.approx(0.75)


def test_rerank_preserves_vector_score():
    c = Chunk(id="x", text="t", source="f.txt", chunk_idx=0, score=0.8, vector_score=0.8, bm25_score=3.0)
    with patch.object(reranker_module, "_get_encoder", return_value=_mock_encoder([0.6])):
        result = reranker_module.rerank("q", [c], top_k=1)
    assert result[0].vector_score == pytest.approx(0.8)
    assert result[0].bm25_score == pytest.approx(3.0)
