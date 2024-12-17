import pytest
from unittest.mock import patch
from app.retrieve.retriever import retrieve
from app.models.chunk import Chunk


def _raw(source: str, idx: int, distance: float = 0.2) -> dict:
    return {
        "text": f"chunk from {source}",
        "source": source,
        "chunk_idx": idx,
        "distance": distance,
    }


@patch("app.retrieve.retriever.query_collection")
@patch("app.retrieve.retriever.embed_texts")
def test_retrieve_returns_chunks(mock_embed, mock_query):
    mock_embed.return_value = [[0.1] * 768]
    mock_query.return_value = [_raw("doc.txt", 0)]

    chunks = retrieve("what is fastapi", "test_col", top_k=5)
    assert len(chunks) == 1
    assert isinstance(chunks[0], Chunk)
    assert chunks[0].score == pytest.approx(0.8)


@patch("app.retrieve.retriever.query_collection")
@patch("app.retrieve.retriever.embed_texts")
def test_retrieve_score_calculated_from_distance(mock_embed, mock_query):
    mock_embed.return_value = [[0.1] * 768]
    mock_query.return_value = [_raw("doc.txt", 0, distance=0.3)]

    chunks = retrieve("query", "col", top_k=1)
    assert chunks[0].score == pytest.approx(0.7)


@patch("app.retrieve.retriever.query_collection")
@patch("app.retrieve.retriever.embed_texts")
def test_retrieve_provenance_fields(mock_embed, mock_query):
    mock_embed.return_value = [[0.1] * 768]
    mock_query.return_value = [_raw("api/docs.txt", 3, distance=0.1)]

    chunks = retrieve("query", "col")
    c = chunks[0]
    assert c.source == "api/docs.txt"
    assert c.chunk_idx == 3
    assert c.id  # non-empty hash
    assert c.score is not None


def test_retrieve_empty_query_raises():
    with pytest.raises(ValueError):
        retrieve("", "col")


def test_retrieve_whitespace_query_raises():
    with pytest.raises(ValueError):
        retrieve("   ", "col")


def test_retrieve_query_too_long_raises():
    with pytest.raises(ValueError):
        retrieve("x" * 1001, "col")


def test_retrieve_top_k_zero_raises():
    with pytest.raises(ValueError):
        retrieve("query", "col", top_k=0)


def test_retrieve_top_k_too_large_raises():
    with pytest.raises(ValueError):
        retrieve("query", "col", top_k=21)


def test_retrieve_invalid_source_type():
    with pytest.raises(ValueError, match="invalid source_type"):
        retrieve("query", "col", source_type="unknown")


@patch("app.retrieve.retriever.query_collection")
@patch("app.retrieve.retriever.embed_texts")
def test_retrieve_passes_source_type_to_store(mock_embed, mock_query):
    mock_embed.return_value = [[0.1] * 768]
    mock_query.return_value = [_raw("doc.txt", 0)]
    retrieve("query", "col", source_type="log")
    mock_query.assert_called_once_with(
        "col", [0.1] * 768, 5, source_type="log"
    )
