import pytest
from httpx import AsyncClient, ASGITransport
from app.history.store import init_history_db, record_query
from app.store.project_store import init_db, create_project
from app.jobs.store import init_jobs_db
from app.ingest.hash_tracker import init_hash_db


@pytest.fixture(autouse=True)
async def setup_db(tmp_path, monkeypatch):
    from app import config
    monkeypatch.setattr(config.settings, "db_path", tmp_path / "test.db")
    await init_db()
    await init_jobs_db()
    await init_hash_db()
    await init_history_db()


async def test_analytics_not_found():
    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/analytics/nonexistent-id")
    assert resp.status_code == 404


async def test_analytics_empty_project():
    project = await create_project("test-proj")
    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get(f"/analytics/{project.id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_queries"] == 0
    assert data["top_sources"] == []
    assert data["daily_volume"] == []


async def test_analytics_with_history():
    project = await create_project("analytics-proj")
    await record_query(project.id, "q1", "a1", ["src1", "src2"], 100, 0.8)
    await record_query(project.id, "q2", "a2", ["src1"], 200, 0.9)

    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get(f"/analytics/{project.id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_queries"] == 2
    assert data["avg_latency_ms"] == pytest.approx(150.0)
    assert data["avg_faithfulness"] == pytest.approx(0.85, abs=0.01)
    sources = {s["source"] for s in data["top_sources"]}
    assert "src1" in sources
