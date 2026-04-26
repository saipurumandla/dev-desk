from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.retrieve import router as retrieve_router
from app.config import Settings
from app.llm import client as client_module
from app.models.chunk import Chunk


def test_local_first_defaults(monkeypatch):
    for var in ("LLM_PROVIDER", "OLLAMA_MODEL", "OLLAMA_THINK"):
        monkeypatch.delenv(var, raising=False)
    s = Settings(_env_file=None)
    assert (s.llm_provider, s.ollama_model, s.ollama_think) == ("ollama", "qwen3.6:27b", False)


@pytest.mark.parametrize("provider,think,expected", [
    ("ollama", False, {"reasoning_effort": "none"}),
    ("ollama", True, {}),
    ("openai", False, {}),
])
def test_thinking_off_only_for_ollama(monkeypatch, provider, think, expected):
    monkeypatch.setattr("app.config.settings.llm_provider", provider)
    monkeypatch.setattr("app.config.settings.ollama_think", think)
    assert client_module._extra() == expected


def _app() -> FastAPI:
    app = FastAPI()
    app.include_router(retrieve_router)
    return app


async def _stream(body: dict):
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as c:
        return await c.post("/retrieve/stream", json=body)


_CHUNK = Chunk(id="c1", text="retry with backoff", source="notes.md", chunk_idx=0, score=0.9)


async def test_stream_says_how_to_fix_missing_model(monkeypatch):
    monkeypatch.setattr("app.config.settings.llm_provider", "ollama")
    monkeypatch.setattr("app.config.settings.ollama_model", "qwen3.6:27b")
    models = MagicMock()
    models.models.list.return_value.data = [MagicMock(id="llama3.1:8b")]
    with patch("app.api.retrieve.get_project", return_value=None), \
         patch("app.api.retrieve.retrieve", return_value=[_CHUNK]), \
         patch.object(client_module, "get_client", return_value=models):
        resp = await _stream({"query": "how to retry", "collection": "docs"})
    assert resp.status_code == 503
    assert "ollama pull qwen3.6:27b" in resp.json()["detail"]


async def test_stream_reports_errors_in_band(monkeypatch):
    monkeypatch.setattr("app.config.settings.llm_provider", "openai")

    def broken(*_):
        yield "partial "
        raise RuntimeError("connection reset")

    with patch("app.api.retrieve.get_project", return_value=None), \
         patch("app.api.retrieve.retrieve", return_value=[_CHUNK]), \
         patch("app.llm.generator.stream_answer", side_effect=broken):
        resp = await _stream({"query": "how to retry", "collection": "docs"})
    body = resp.text
    assert '"token": "partial "' in body
    assert "answer failed: connection reset" in body
    assert body.rstrip().endswith("data: [DONE]")


def test_startup_survives_missing_model(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from app import main
    monkeypatch.setattr("app.config.settings.llm_provider", "ollama")
    monkeypatch.setattr("app.config.settings.db_path", tmp_path / "t.db")
    with patch.object(main, "verify_ollama_model", side_effect=RuntimeError("Model 'qwen3.6:27b' is not pulled")), \
         patch.object(main, "run_worker", return_value=None), \
         patch.object(main, "connector_scheduler_loop", return_value=None), \
         patch.object(main, "archive_sweeper_loop", return_value=None):
        with TestClient(main.app) as c:
            assert c.get("/health").json() == {"status": "ok"}
