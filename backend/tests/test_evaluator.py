import pytest
from app.models.chunk import Chunk
from app.eval.evaluator import faithfulness, context_precision, evaluate


def _chunk(text: str) -> Chunk:
    return Chunk(id="x", text=text, source="f.txt", chunk_idx=0, score=0.9)


def test_faithfulness_perfect():
    chunks = [_chunk("the server crashed due to memory error")]
    answer = "server crashed memory error"
    score = faithfulness(answer, chunks)
    assert score == pytest.approx(1.0)


def test_faithfulness_no_overlap():
    chunks = [_chunk("apple banana cherry")]
    answer = "the database connection failed"
    score = faithfulness(answer, chunks)
    assert score < 0.3


def test_faithfulness_empty_answer():
    assert faithfulness("", [_chunk("some text")]) == 0.0


def test_faithfulness_empty_chunks():
    assert faithfulness("answer", []) == 0.0


def test_context_precision_all_relevant():
    chunks = [_chunk("error 404 not found"), _chunk("error handler returns 404")]
    score = context_precision("error 404", chunks)
    assert score == pytest.approx(1.0)


def test_context_precision_none_relevant():
    chunks = [_chunk("banana smoothie recipe"), _chunk("cats are cute")]
    score = context_precision("database connection timeout", chunks)
    assert score == 0.0


def test_context_precision_partial():
    chunks = [_chunk("connection timeout occurred"), _chunk("banana split")]
    score = context_precision("connection timeout", chunks)
    assert score == pytest.approx(0.5)


def test_context_precision_empty_chunks():
    assert context_precision("query", []) == 0.0


def test_evaluate_returns_result():
    chunks = [_chunk("fastapi server returns 422 on bad request")]
    result = evaluate("422 error", "server returns 422", chunks)
    assert 0.0 <= result.faithfulness <= 1.0
    assert 0.0 <= result.context_precision <= 1.0
