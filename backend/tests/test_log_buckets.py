import asyncio
import json
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
import respx

from app.incidents.buckets import bucket_of, init_buckets_db, log_fields, parse_time, record_logs, series


@pytest.fixture
async def db(tmp_path, monkeypatch):
    monkeypatch.setattr("app.config.settings.db_path", tmp_path / "t.db")
    await init_buckets_db()


def test_times_in_many_shapes():
    assert parse_time("2026-09-05T08:01:12Z") == datetime(2026, 9, 5, 8, 1, 12)
    assert parse_time("2026-09-05T10:01:12+02:00") == datetime(2026, 9, 5, 8, 1, 12)
    assert parse_time(1788595272) == parse_time(1788595272000)
    assert parse_time("yesterday") is None and parse_time(None) is None


def test_fields_have_aliases_and_defaults():
    assert log_fields({"@timestamp": "2026-09-05T08:01:12Z", "Severity": "WARN", "app": "api"}) == {
        "log_time": "2026-09-05T08:01:12", "level": "warning", "service": "api"}
    assert log_fields({"time": "2026-09-05T08:01:12Z", "msg": "x"})["level"] == "info"
    assert log_fields({"msg": "no time"}) == {}


def test_five_minute_buckets():
    assert bucket_of(datetime(2026, 9, 5, 8, 4, 59)) == "2026-09-05T08:00"
    assert bucket_of(datetime(2026, 9, 5, 8, 5, 0)) == "2026-09-05T08:05"


async def test_counts_add_up(db):
    logs = [log_fields({"timestamp": f"2026-09-05T08:0{m}:00Z", "level": "error", "service": "worker"}) for m in (1, 2, 6)]
    await record_logs("p1", logs)
    await record_logs("p1", logs[:1])
    await record_logs("p2", logs)
    rows = await series("p1", "2026-09-05T00:00", "2026-09-06T00:00")
    assert [(r["bucket"], r["count"]) for r in rows] == [("2026-09-05T08:00", 3), ("2026-09-05T08:05", 1)]


@respx.mock
async def test_connector_sync_counts_new_entries_once(tmp_path, monkeypatch):
    from app.connectors.commit_links import init_commit_links_db
    from app.connectors.models import ConnectorType, create_connector, get_connector, init_connectors_db
    from app.connectors.progress import final_event
    from app.connectors.runner import run_connector
    from app.ingest.hash_tracker import init_hash_db
    from app.jobs.store import init_jobs_db
    from app.models.project import Project
    monkeypatch.setattr("app.config.settings.db_path", tmp_path / "t.db")
    for init in (init_jobs_db, init_connectors_db, init_hash_db, init_commit_links_db, init_buckets_db):
        await init()
    entries = [{"timestamp": f"2026-09-05T08:0{i}:00Z", "level": "ERROR", "service": "payment-worker", "message": f"timeout {i}"} for i in range(3)]
    respx.get("https://logs.example.com/events").mock(return_value=httpx.Response(200, json={"data": entries}))
    config = await create_connector("p1", ConnectorType.http_log, json.dumps({"url": "https://logs.example.com/events"}), 15, None)
    project = Project(id="p1", name="b", collection_name="b-1234abcd", created_at="2026-09-01T00:00:00")
    with patch("app.connectors.runner.get_project", AsyncMock(return_value=project)), \
         patch("app.connectors.runner.embed_texts", side_effect=lambda t: [[0.1]] * len(t)), \
         patch("app.connectors.runner.upsert_chunks", MagicMock()), \
         patch("app.connectors.runner.delete_source", MagicMock()):
        for _ in range(2):
            job = await run_connector(await get_connector(config.id))
            while not final_event(job):
                await asyncio.sleep(0.02)
    rows = await series("p1", "2026-09-05T00:00", "2026-09-06T00:00")
    assert rows == [{"service": "payment-worker", "level": "error", "bucket": "2026-09-05T08:00", "count": 3}]
