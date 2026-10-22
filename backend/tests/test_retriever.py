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
@patch("app.retrieve.retriever.embed_query")
def test_retrieve_returns_chunks(mock_embed, mock_query):
    mock_embed.return_value = [0.1] * 768
    mock_query.return_value = [_raw("doc.txt", 0)]

    chunks = retrieve("what is fastapi", "test_col", top_k=5)
    assert len(chunks) == 1
    assert isinstance(chunks[0], Chunk)
    assert chunks[0].score == pytest.approx(0.8)


@patch("app.retrieve.retriever.query_collection")
@patch("app.retrieve.retriever.embed_query")
def test_retrieve_score_calculated_from_distance(mock_embed, mock_query):
    mock_embed.return_value = [0.1] * 768
    mock_query.return_value = [_raw("doc.txt", 0, distance=0.3)]

    chunks = retrieve("query", "col", top_k=1)
    assert chunks[0].score == pytest.approx(0.7)


@patch("app.retrieve.retriever.query_collection")
@patch("app.retrieve.retriever.embed_query")
def test_retrieve_provenance_fields(mock_embed, mock_query):
    mock_embed.return_value = [0.1] * 768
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
@patch("app.retrieve.retriever.embed_query")
def test_retrieve_passes_source_type_to_store(mock_embed, mock_query):
    mock_embed.return_value = [0.1] * 768
    mock_query.return_value = [_raw("doc.txt", 0)]
    with patch("app.retrieve.retriever.keyword_search", return_value=[]) as kw:
        retrieve("query", "col", source_type="log")
    mock_query.assert_called_once_with("col", [0.1] * 768, 50, source_type="log")
    kw.assert_called_once_with("col", "query", 50, "log")


def test_keyword_only_hits_are_found_and_cache_follows_writes():
    from app.models.chunk import Chunk as C
    from app.retrieve.keyword import _cache
    from app.store.vector_store import delete_source, upsert_chunks
    docs = [C(id=f"d{i}", text=t, source=f"doc{i}.md", chunk_idx=0) for i, t in
            enumerate(["restart the payment worker", "PL-1004 issuer timeout", "onboarding buddy"])]
    upsert_chunks("kwcol", docs, [[1.0, 0.0], [0.0, 1.0], [0.7, 0.7]])
    with patch("app.retrieve.retriever.embed_query", return_value=[1.0, 0.0]):
        top = retrieve("PL-1004", "kwcol", top_k=1)
        assert top[0].source == "doc1.md"  # vector alone would say doc0
        first = _cache[("kwcol", None)][0]
        delete_source("kwcol", "doc1.md")
        assert all(c.source != "doc1.md" for c in retrieve("PL-1004", "kwcol", top_k=3))
        assert _cache[("kwcol", None)][0] != first


def test_reranker_reorders_the_pool(monkeypatch):
    from unittest.mock import MagicMock
    from app.models.chunk import Chunk as C
    from app.store.vector_store import upsert_chunks
    docs = [C(id=f"r{i}", text=t, source=f"r{i}.md", chunk_idx=0) for i, t in
            enumerate(["general notes", "how to rotate keys every 90 days", "key rotation history"])]
    upsert_chunks("rrcol", docs, [[1.0, 0.0], [0.0, 1.0], [0.6, 0.8]])
    encoder = MagicMock()
    encoder.predict.side_effect = lambda pairs: [5.0 if "90 days" in t else 0.0 for _, t in pairs]
    monkeypatch.setattr("app.config.settings.reranker", "some/model")
    with patch("app.retrieve.reranker._get_encoder", return_value=encoder) as get, \
         patch("app.retrieve.retriever.embed_query", return_value=[1.0, 0.0]):
        top = retrieve("rotate keys", "rrcol", top_k=1)
    assert top[0].source == "r1.md" and get.call_args.args == ("some/model",)
