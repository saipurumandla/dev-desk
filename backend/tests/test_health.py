import pytest
from unittest.mock import patch, MagicMock
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI
from app.api.health import router


def _app() -> FastAPI:
    app = FastAPI()
    app.include_router(router)
    return app


async def test_health_always_ok():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


async def test_readiness_all_passing(tmp_path, monkeypatch):
    from app import config
    monkeypatch.setattr(config.settings, "db_path", tmp_path / "test.db")
    monkeypatch.setattr(config.settings, "llm_provider", "openai")

    from app.jobs.store import init_jobs_db
    from app.store.project_store import init_db
    from app.ingest.hash_tracker import init_hash_db
    from app.history.store import init_history_db
    await init_db()
    await init_jobs_db()
    await init_hash_db()
    await init_history_db()

    with patch("app.api.health._check_chromadb", return_value=None), \
         patch("app.api.health._check_llm", return_value=None):
        async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as client:
            resp = await client.get("/health/ready")

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["checks"]["sqlite"] == "ok"


async def test_readiness_degraded_on_failure(tmp_path, monkeypatch):
    from app import config
    monkeypatch.setattr(config.settings, "db_path", tmp_path / "test.db")
    monkeypatch.setattr(config.settings, "llm_provider", "openai")

    from app.jobs.store import init_jobs_db
    from app.store.project_store import init_db
    from app.ingest.hash_tracker import init_hash_db
    from app.history.store import init_history_db
    await init_db()
    await init_jobs_db()
    await init_hash_db()
    await init_history_db()

    with patch("app.api.health._check_chromadb", return_value="connection refused"), \
         patch("app.api.health._check_llm", return_value=None):
        async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as client:
            resp = await client.get("/health/ready")

    assert resp.status_code == 503
    data = resp.json()
    assert data["status"] == "degraded"
    assert data["checks"]["chromadb"] == "connection refused"
    assert data["checks"]["sqlite"] == "ok"
