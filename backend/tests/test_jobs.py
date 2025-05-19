import pytest
from httpx import AsyncClient, ASGITransport
from app.jobs.store import create_job, get_job, update_job, JobStatus, init_jobs_db


@pytest.fixture(autouse=True)
async def setup_db(tmp_path, monkeypatch):
    from app import config
    db = tmp_path / "test.db"
    monkeypatch.setattr(config.settings, "db_path", db)
    await init_jobs_db()


async def test_create_job():
    job = await create_job("proj-1", total_files=3)
    assert job.id is not None
    assert job.project_id == "proj-1"
    assert job.status == JobStatus.pending
    assert job.total_files == 3
    assert job.processed_files == 0


async def test_get_job_not_found():
    result = await get_job("nonexistent-id")
    assert result is None


async def test_update_job_running():
    job = await create_job("proj-2")
    await update_job(job.id, JobStatus.running)
    updated = await get_job(job.id)
    assert updated.status == JobStatus.running
    assert updated.started_at is not None


async def test_update_job_completed():
    job = await create_job("proj-3")
    await update_job(job.id, JobStatus.completed, processed_files=1)
    updated = await get_job(job.id)
    assert updated.status == JobStatus.completed
    assert updated.processed_files == 1
    assert updated.completed_at is not None


async def test_update_job_failed():
    job = await create_job("proj-4")
    await update_job(job.id, JobStatus.failed, error="disk full")
    updated = await get_job(job.id)
    assert updated.status == JobStatus.failed
    assert updated.error == "disk full"
    assert updated.completed_at is not None


async def test_job_status_api(tmp_path, monkeypatch):
    from app import config
    from app.main import app
    db = tmp_path / "api_test.db"
    monkeypatch.setattr(config.settings, "db_path", db)
    await init_jobs_db()

    job = await create_job("proj-api")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get(f"/projects/jobs/{job.id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == job.id
    assert data["status"] == "pending"


async def test_job_status_not_found(tmp_path, monkeypatch):
    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/projects/jobs/does-not-exist")
    assert resp.status_code == 404
