import pytest
from unittest.mock import MagicMock, patch
from app.llm import client as client_module
from app.llm import generator as gen_module
from app.llm.generator import generate_answer, verify_ollama_model
from app.models.chunk import Chunk


def _chunk(idx: int) -> Chunk:
    return Chunk(id=f"id{idx}", text=f"text {idx}", source="doc.txt", chunk_idx=idx, score=0.9)


def _mock_completion(text: str) -> MagicMock:
    m = MagicMock()
    m.choices[0].message.content = text
    return m


@pytest.fixture(autouse=True)
def reset_client():
    client_module._client = None
    yield
    client_module._client = None


@patch("app.llm.generator.get_client")
def test_generate_returns_answer_and_citations(mock_get_client):
    mock_get_client.return_value.chat.completions.create.return_value = _mock_completion("Answer here [1]")
    answer, citations = generate_answer("what is this?", [_chunk(0), _chunk(1)])
    assert answer == "Answer here [1]"
    assert citations == ["id0", "id1"]


@patch("app.llm.generator.get_client")
def test_generate_caps_context_at_8_chunks(mock_get_client):
    mock_get_client.return_value.chat.completions.create.return_value = _mock_completion("ok")
    _, citations = generate_answer("query", [_chunk(i) for i in range(12)])
    assert len(citations) == 8


@patch("app.llm.generator.get_client")
def test_generate_empty_chunks(mock_get_client):
    mock_get_client.return_value.chat.completions.create.return_value = _mock_completion("I don't know")
    answer, citations = generate_answer("query", [])
    assert citations == []
    assert answer == "I don't know"


def test_openai_client_uses_default_constructor(monkeypatch):
    monkeypatch.setattr("app.config.settings.llm_provider", "openai")
    with patch("app.llm.client.OpenAI") as mock_openai:
        mock_openai.return_value = MagicMock()
        gen_module.get_client()
    mock_openai.assert_called_once_with()


def test_ollama_client_uses_base_url(monkeypatch):
    monkeypatch.setattr("app.config.settings.llm_provider", "ollama")
    monkeypatch.setattr("app.config.settings.ollama_base_url", "http://localhost:11434/v1")
    monkeypatch.setattr("app.config.settings.ollama_model", "llama3.2")
    with patch("app.llm.client.OpenAI") as mock_openai:
        mock_openai.return_value = MagicMock()
        gen_module.get_client()
    mock_openai.assert_called_once_with(base_url="http://localhost:11434/v1", api_key="ollama")


def test_active_model_openai(monkeypatch):
    monkeypatch.setattr("app.config.settings.llm_provider", "openai")
    monkeypatch.setattr("app.config.settings.openai_model", "gpt-4o-mini")
    assert gen_module._active_model() == "gpt-4o-mini"


def test_active_model_openai_configurable(monkeypatch):
    monkeypatch.setattr("app.config.settings.llm_provider", "openai")
    monkeypatch.setattr("app.config.settings.openai_model", "gpt-4o")
    assert gen_module._active_model() == "gpt-4o"


def test_verify_ollama_model_passes(monkeypatch):
    monkeypatch.setattr("app.config.settings.llm_provider", "ollama")
    monkeypatch.setattr("app.config.settings.ollama_model", "llama3.2")
    mock_model = MagicMock()
    mock_model.id = "llama3.2"
    with patch.object(client_module, "get_client") as mock_client:
        mock_client.return_value.models.list.return_value.data = [mock_model]
        verify_ollama_model()  # should not raise


def test_verify_ollama_model_not_pulled(monkeypatch):
    monkeypatch.setattr("app.config.settings.llm_provider", "ollama")
    monkeypatch.setattr("app.config.settings.ollama_model", "mistral")
    mock_model = MagicMock()
    mock_model.id = "llama3.2"
    with patch.object(client_module, "get_client") as mock_client:
        mock_client.return_value.models.list.return_value.data = [mock_model]
        with pytest.raises(RuntimeError, match="not pulled"):
            verify_ollama_model()


def test_verify_ollama_model_unreachable(monkeypatch):
    monkeypatch.setattr("app.config.settings.llm_provider", "ollama")
    monkeypatch.setattr("app.config.settings.ollama_model", "llama3.2")
    with patch.object(client_module, "get_client") as mock_client:
        mock_client.return_value.models.list.side_effect = Exception("connection refused")
        with pytest.raises(RuntimeError, match="Could not reach Ollama"):
            verify_ollama_model()


def test_active_model_ollama(monkeypatch):
    monkeypatch.setattr("app.config.settings.llm_provider", "ollama")
    monkeypatch.setattr("app.config.settings.ollama_model", "mistral")
    assert gen_module._active_model() == "mistral"
