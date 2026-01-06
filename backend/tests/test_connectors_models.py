import pytest
from app.connectors.models import (
    ConnectorType,
    ConnectorConfig,
    ConnectorRun,
    init_connectors_db,
    create_connector,
    get_connector,
    list_connectors,
    update_connector,
    delete_connector,
    mark_polled,
    get_due_connectors,
    create_run,
    finish_run,
)


@pytest.fixture(autouse=True)
async def setup_db(tmp_path, monkeypatch):
    from app import config
    monkeypatch.setattr(config.settings, "db_path", tmp_path / "test.db")
    from app.jobs.store import init_jobs_db
    await init_jobs_db()
    await init_connectors_db()


@pytest.mark.asyncio
async def test_create_and_get_connector():
    c = await create_connector(
        project_id="proj-1",
        connector_type=ConnectorType.github_issues,
        config_json='{"owner":"acme","repo":"core"}',
        poll_interval=15,
        retention_days=30,
    )
    assert c.id
    assert c.project_id == "proj-1"
    assert c.connector_type == ConnectorType.github_issues
    assert c.poll_interval == 15
    assert c.retention_days == 30
    assert c.is_active is True

    fetched = await get_connector(c.id)
    assert fetched.id == c.id


@pytest.mark.asyncio
async def test_list_connectors():
    await create_connector("p1", ConnectorType.github_issues, "{}", 15, 60)
    await create_connector("p1", ConnectorType.http_log, "{}", 30, None)
    await create_connector("p2", ConnectorType.github_issues, "{}", 15, 60)

    p1 = await list_connectors("p1")
    assert len(p1) == 2
    p2 = await list_connectors("p2")
    assert len(p2) == 1


@pytest.mark.asyncio
async def test_update_connector():
    c = await create_connector("p1", ConnectorType.http_log, "{}", 15, 60)
    updated = await update_connector(c.id, poll_interval=60, is_active=False)
    assert updated.poll_interval == 60
    assert updated.is_active is False


@pytest.mark.asyncio
async def test_delete_connector():
    c = await create_connector("p1", ConnectorType.github_issues, "{}", 15, 60)
    await delete_connector(c.id)
    assert await get_connector(c.id) is None


@pytest.mark.asyncio
async def test_get_due_connectors():
    c = await create_connector("p1", ConnectorType.github_issues, "{}", 15, 60)
    due = await get_due_connectors()
    ids = [d.id for d in due]
    assert c.id in ids  # never polled → always due


@pytest.mark.asyncio
async def test_not_due_after_mark_polled():
    c = await create_connector("p1", ConnectorType.github_issues, "{}", 99999, 60)
    await mark_polled(c.id, "completed")
    due = await get_due_connectors()
    ids = [d.id for d in due]
    assert c.id not in ids


@pytest.mark.asyncio
async def test_create_and_finish_run():
    c = await create_connector("p1", ConnectorType.github_issues, "{}", 15, 60)
    run = await create_run(c.id, "job-abc")
    assert run.connector_id == c.id
    assert run.job_id == "job-abc"

    await finish_run(run.id, items_fetched=10, items_new=8, items_duplicate=2)
    from app.connectors.models import get_run
    updated = await get_run(run.id)
    assert updated.items_fetched == 10
    assert updated.items_new == 8
    assert updated.completed_at is not None


@pytest.mark.asyncio
async def test_retention_days_none_allowed():
    c = await create_connector("p1", ConnectorType.http_log, "{}", 15, None)
    assert c.retention_days is None
