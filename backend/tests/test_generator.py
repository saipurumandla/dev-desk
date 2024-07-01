import pytest
from unittest.mock import MagicMock, patch
from app.llm.generator import generate_answer
from app.ingest.chunker import Chunk


def _chunk(idx: int) -> Chunk:
    return Chunk(id=f"id{idx}", text=f"text {idx}", source="doc.txt", chunk_idx=idx, score=0.9)


@patch("app.llm.generator.get_client")
def test_generate_returns_answer_and_citations(mock_get_client):
    mock_completion = MagicMock()
    mock_completion.choices[0].message.content = "Answer here [1]"
    mock_get_client.return_value.chat.completions.create.return_value = mock_completion

    answer, citations = generate_answer("what is this?", [_chunk(0), _chunk(1)])

    assert answer == "Answer here [1]"
    assert citations == ["id0", "id1"]


@patch("app.llm.generator.get_client")
def test_generate_caps_context_at_8_chunks(mock_get_client):
    mock_completion = MagicMock()
    mock_completion.choices[0].message.content = "ok"
    mock_get_client.return_value.chat.completions.create.return_value = mock_completion

    chunks = [_chunk(i) for i in range(12)]
    _, citations = generate_answer("query", chunks)

    assert len(citations) == 8


@patch("app.llm.generator.get_client")
def test_generate_empty_chunks(mock_get_client):
    mock_completion = MagicMock()
    mock_completion.choices[0].message.content = "I don't know"
    mock_get_client.return_value.chat.completions.create.return_value = mock_completion

    answer, citations = generate_answer("query", [])
    assert citations == []
    assert answer == "I don't know"
