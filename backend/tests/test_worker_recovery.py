import pytest
from app.jobs.store import create_job, get_job, update_job, JobStatus, init_jobs_db, list_incomplete_jobs
from app.jobs.worker import recover_jobs


@pytest.fixture(autouse=True)
async def setup_db(tmp_path, monkeypatch):
    from app import config
    monkeypatch.setattr(config.settings, "db_path", tmp_path / "test.db")
    await init_jobs_db()


async def test_list_incomplete_jobs_empty():
    assert await list_incomplete_jobs() == []


async def test_list_incomplete_jobs_returns_pending_and_running():
    j1 = await create_job("p1")
    j2 = await create_job("p2")
    j3 = await create_job("p3")
    await update_job(j2.id, JobStatus.running)
    await update_job(j3.id, JobStatus.completed, processed_files=1)

    incomplete = await list_incomplete_jobs()
    ids = {j.id for j in incomplete}
    assert j1.id in ids
    assert j2.id in ids
    assert j3.id not in ids


async def test_recover_jobs_marks_failed():
    j1 = await create_job("p1")
    j2 = await create_job("p2")
    await update_job(j2.id, JobStatus.running)

    await recover_jobs()

    r1 = await get_job(j1.id)
    r2 = await get_job(j2.id)
    assert r1.status == JobStatus.failed
    assert r2.status == JobStatus.failed
    assert "restarted" in r1.error
    assert "restarted" in r2.error


async def test_recover_jobs_skips_completed():
    j = await create_job("p1")
    await update_job(j.id, JobStatus.completed, processed_files=1)

    await recover_jobs()

    result = await get_job(j.id)
    assert result.status == JobStatus.completed


async def test_recover_jobs_noop_when_none_incomplete():
    j = await create_job("p1")
    await update_job(j.id, JobStatus.completed, processed_files=1)
    await recover_jobs()  # should not raise
