from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.retrieve import router as retrieve_router
from app.history.recorder import source_names
from app.history.routes import router as history_router
from app.history.store import init_history_db, list_history
from app.models.chunk import Chunk

PROJECT = SimpleNamespace(id="proj-1", collection_name="billing-1234abcd")
CHUNKS = [
    Chunk(id="a", text="retry the payment worker with backoff", source="runbook.md", chunk_idx=0, score=0.9),
    Chunk(id="b", text="worker logs show timeouts", source="api.log", chunk_idx=0, score=0.8),
    Chunk(id="c", text="more of the runbook", source="runbook.md", chunk_idx=1, score=0.7),
]


@pytest.fixture(autouse=True)
async def db(tmp_path, monkeypatch):
    monkeypatch.setattr("app.config.settings.db_path", tmp_path / "t.db")
    monkeypatch.setattr("app.config.settings.llm_provider", "openai")
    await init_history_db()


def _app() -> FastAPI:
    app = FastAPI()
    app.include_router(retrieve_router)
    app.include_router(history_router)
    return app


async def _ask(answer_tokens, project=PROJECT):
    def stream(*_):
        for t in answer_tokens:
            if isinstance(t, Exception):
                raise t
            yield t

    with patch("app.api.retrieve.get_project", AsyncMock(return_value=project)), \
         patch("app.api.retrieve.retrieve", return_value=CHUNKS), \
         patch("app.llm.generator.stream_answer", side_effect=stream):
        async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://t") as c:
            return await c.post("/retrieve/stream", json={"query": "why does the worker retry?", "collection": "proj-1"})


def test_source_names_once_each_in_rank_order():
    assert source_names(CHUNKS) == ["runbook.md", "api.log"]


async def test_answered_question_is_recorded():
    resp = await _ask(["The worker ", "retries with backoff [1]."])
    assert resp.text.rstrip().endswith("[DONE]")
    [entry] = await list_history("proj-1")
    assert entry.query == "why does the worker retry?"
    assert entry.answer == "The worker retries with backoff [1]."
    assert entry.source_ids == ["runbook.md", "api.log"]
    assert 0 < entry.faithfulness_score <= 1


async def test_failed_answer_is_not_recorded():
    await _ask(["partial ", RuntimeError("connection reset")])
    assert await list_history("proj-1") == []


async def test_unknown_collection_is_not_recorded():
    await _ask(["fine"], project=None)
    assert await list_history("proj-1") == []


async def test_history_route_newest_first():
    await _ask(["first"])
    await _ask(["second"])
    with patch("app.history.routes.get_project", AsyncMock(return_value=PROJECT)):
        async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://t") as c:
            resp = await c.get("/history/proj-1?limit=1")
    assert resp.status_code == 200
    assert [e["answer"] for e in resp.json()] == ["second"]


async def test_history_route_unknown_project():
    with patch("app.history.routes.get_project", AsyncMock(return_value=None)):
        async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://t") as c:
            resp = await c.get("/history/nope")
    assert resp.status_code == 404
