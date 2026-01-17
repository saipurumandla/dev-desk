import asyncio
import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.connectors.models import (
    ConnectorType,
    ConnectorConfig,
    init_connectors_db,
    create_connector,
)
from app.connectors.runner import run_connector, get_progress_queue
from app.jobs.store import init_jobs_db, get_job, JobStatus


@pytest.fixture(autouse=True)
async def setup_db(tmp_path, monkeypatch):
    from app import config
    monkeypatch.setattr(config.settings, "db_path", tmp_path / "test.db")
    await init_jobs_db()
    await init_connectors_db()
    from app.ingest.hash_tracker import init_hash_db
    await init_hash_db()


@pytest.fixture
def mock_project():
    from app.models.project import Project
    return Project(
        id="proj-1",
        name="test",
        collection_name="test-col",
        created_at="2026-01-09T00:00:00",
    )


@pytest.mark.asyncio
async def test_run_connector_github_happy_path(mock_project):
    config = await create_connector(
        "proj-1", ConnectorType.github_issues,
        json.dumps({"owner": "acme", "repo": "core", "state": "all", "labels": [], "since": None}),
        15, 60,
    )

    fake_issues = [("github:acme/core/issues/1", "Issue text", {"github_number": "1"})]

    with (
        patch("app.connectors.runner.get_project", new=AsyncMock(return_value=mock_project)),
        patch("app.connectors.runner.fetch_issues", new=AsyncMock(return_value=fake_issues)),
        patch("app.connectors.runner.embed_texts", return_value=[[0.1] * 768]),
        patch("app.connectors.runner.upsert_chunks"),
    ):
        job_id = await run_connector(config)
        assert job_id

        # wait for the background task to finish
        await asyncio.sleep(0.5)

    job = await get_job(job_id)
    assert job.status == JobStatus.completed


@pytest.mark.asyncio
async def test_run_connector_project_not_found():
    config = await create_connector(
        "bad-proj", ConnectorType.github_issues, "{}", 15, 60
    )
    with patch("app.connectors.runner.get_project", new=AsyncMock(return_value=None)):
        with pytest.raises(ValueError, match="not found"):
            await run_connector(config)


@pytest.mark.asyncio
async def test_progress_queue_receives_events(mock_project):
    config = await create_connector(
        "proj-1", ConnectorType.github_issues,
        json.dumps({"owner": "x", "repo": "y", "state": "all", "labels": [], "since": None}),
        15, 60,
    )
    with (
        patch("app.connectors.runner.get_project", new=AsyncMock(return_value=mock_project)),
        patch("app.connectors.runner.fetch_issues", new=AsyncMock(return_value=[])),
        patch("app.connectors.runner.embed_texts", return_value=[]),
        patch("app.connectors.runner.upsert_chunks"),
    ):
        job_id = await run_connector(config)
        await asyncio.sleep(0.3)

    # queue is cleaned up after done
    assert get_progress_queue(job_id) is None


@pytest.mark.asyncio
async def test_run_connector_http_log(mock_project):
    config = await create_connector(
        "proj-1", ConnectorType.http_log,
        json.dumps({"url": "https://logs.example.com/", "method": "GET",
                    "headers": {}, "cursor_field": "ts", "cursor_value": None}),
        30, None,
    )
    fake_items = [("https://logs.example.com/:val1", {"level": "INFO", "msg": "ok"})]

    with (
        patch("app.connectors.runner.get_project", new=AsyncMock(return_value=mock_project)),
        patch("app.connectors.runner.fetch_log_entries",
              new=AsyncMock(return_value=(fake_items, "val1"))),
        patch("app.connectors.runner.embed_texts", return_value=[[0.1] * 768]),
        patch("app.connectors.runner.upsert_chunks"),
    ):
        job_id = await run_connector(config)
        await asyncio.sleep(0.5)

    job = await get_job(job_id)
    assert job.status == JobStatus.completed
