from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.connectors.commit_links import init_commit_links_db, record_commits, record_issues
from app.incidents.buckets import init_buckets_db, init_rules_db, log_fields, record_logs


@pytest.fixture
async def db(tmp_path, monkeypatch):
    monkeypatch.setattr("app.config.settings.db_path", tmp_path / "t.db")
    for init in (init_buckets_db, init_rules_db, init_commit_links_db):
        await init()


async def get(path, **params):
    from app.api.incidents import router
    app = FastAPI()
    app.include_router(router)
    logs = MagicMock(return_value=[
        {"id": "a", "text": "timestamp: 2026-09-05T10:02:10Z\nlevel: ERROR\nservice: worker\nmessage: charge timeout",
         "log_time": "2026-09-05T10:02:10", "source": "logs:1"},
        {"id": "b", "text": "ERROR old", "log_time": "2026-09-04T10:02:10", "source": "logs:2"},
    ])
    with patch("app.api.incidents.get_project", AsyncMock(return_value=SimpleNamespace(id="p1", collection_name="col"))), \
         patch("app.api.incidents.log_chunks", logs):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            return await c.get(path, params=params)


async def call(path, **params):
    return (await get(path, **params)).json()


async def record_spike():
    logs = []
    for i, n in enumerate([3] * 24 + [40, 55]):
        t = f"2026-09-05T{8 + i * 5 // 60:02d}:{i * 5 % 60:02d}:30Z"
        logs += [log_fields({"timestamp": t, "level": "error", "service": "worker"})] * n
    await record_logs("p1", logs)


async def test_timeline_puts_deploy_spike_and_reports_in_order(db):
    await record_spike()
    await record_commits("p1", "billing", [
        {"sha": "c1", "date": "2026-09-05T11:55:00+02:00", "author": "Ana", "message": "retry without backoff\n\nbody", "files": ["app/worker.py"]},
        {"sha": "c0", "date": "2026-09-01T09:00:00Z", "author": "Ana", "message": "old", "files": []},
    ])
    await record_issues("p1", [{"github_repo": "acme/billing", "github_number": "41", "github_title": "Charges failing",
                                "github_state": "open", "created_at": "2026-09-05T10:07:00Z"}])
    events = await call("/incidents/p1/timeline", start="2026-09-05T08:00", end="2026-09-05T12:00")
    assert [(e["kind"], e["time"]) for e in events] == [
        ("commit", "2026-09-05T09:55"), ("spike", "2026-09-05T10:00"), ("issue", "2026-09-05T10:07")]
    assert events[0]["title"] == "retry without backoff" and events[0]["files"] == ["app/worker.py"]
    assert events[1]["title"] == "error spike in worker" and events[1]["end"] == "2026-09-05T10:10"
    assert events[2]["title"] == "#41 Charges failing"


async def test_logs_of_a_spike_are_cut_to_the_window(db):
    rows = await call("/incidents/p1/logs", service="worker", level="error", start="2026-09-05T10:00", end="2026-09-05T10:10")
    assert [(r["id"], r["text"]) for r in rows] == [("a", "ERROR charge timeout")]


@pytest.mark.parametrize("start, end", [
    ("2026-09-05T08:00Z", "2026-09-05T12:00Z"),
    ("2026-09-05T08:00:00+00:00", "2026-09-05T12:00"),
    ("2026-09-05T10:00:00+02:00", "2026-09-05T14:00:00+02:00"),
])
async def test_window_with_offset_finds_same_spike(db, start, end):
    await record_spike()
    events = await call("/incidents/p1/timeline", start=start, end=end)
    assert [(e["kind"], e["time"]) for e in events] == [("spike", "2026-09-05T10:00")]


@pytest.mark.parametrize("path", ["timeline", "spikes", "logs"])
@pytest.mark.parametrize("start, end", [("abc", "2026-09-05T12:00"), ("2026-09-05T12:00", "2026-09-05T08:00")])
async def test_bad_window_is_422(db, path, start, end):
    extra = {"service": "worker", "level": "error"} if path == "logs" else {}
    resp = await get(f"/incidents/p1/{path}", start=start, end=end, **extra)
    assert resp.status_code == 422
