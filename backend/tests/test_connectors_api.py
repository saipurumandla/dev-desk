import json
import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _mock_project(project_id="proj-1"):
    from app.models.project import Project
    return Project(
        id=project_id, name="test",
        collection_name="test-col",
        created_at="2026-01-28T00:00:00",
    )


def _mock_connector(connector_id="conn-1", project_id="proj-1"):
    from app.connectors.models import ConnectorConfig, ConnectorType
    return ConnectorConfig(
        id=connector_id, project_id=project_id,
        connector_type=ConnectorType.github_issues,
        config_json='{"owner":"acme","repo":"core","state":"all","labels":[],"since":null}',
        poll_interval=15, retention_days=60,
        created_at="2026-01-28T00:00:00",
    )


@pytest.mark.anyio
async def test_list_connectors():
    with (
        patch("app.api.connectors.get_project", new=AsyncMock(return_value=_mock_project())),
        patch("app.api.connectors.list_connectors", new=AsyncMock(return_value=[_mock_connector()])),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/connectors/proj-1")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


@pytest.mark.anyio
async def test_list_connectors_project_not_found():
    with patch("app.api.connectors.get_project", new=AsyncMock(return_value=None)):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/connectors/bad-proj")
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_create_connector_github():
    payload = {
        "connector_type": "github_issues",
        "config_json": json.dumps({"owner": "acme", "repo": "core", "state": "all", "labels": []}),
        "poll_interval": 15,
        "retention_days": 30,
    }
    with (
        patch("app.api.connectors.get_project", new=AsyncMock(return_value=_mock_project())),
        patch("app.api.connectors.create_connector", new=AsyncMock(return_value=_mock_connector())),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/connectors/proj-1", json=payload)
    assert resp.status_code == 201


@pytest.mark.anyio
async def test_create_connector_invalid_poll_interval():
    payload = {
        "connector_type": "github_issues",
        "config_json": json.dumps({"owner": "acme", "repo": "core", "state": "all", "labels": []}),
        "poll_interval": 9999,
    }
    with patch("app.api.connectors.get_project", new=AsyncMock(return_value=_mock_project())):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/connectors/proj-1", json=payload)
    assert resp.status_code == 422


@pytest.mark.anyio
async def test_create_connector_invalid_github_owner():
    payload = {
        "connector_type": "github_issues",
        "config_json": json.dumps({"owner": "acme;drop table", "repo": "core", "state": "all", "labels": []}),
        "poll_interval": 15,
    }
    with patch("app.api.connectors.get_project", new=AsyncMock(return_value=_mock_project())):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/connectors/proj-1", json=payload)
    assert resp.status_code == 422


@pytest.mark.anyio
async def test_patch_connector():
    with (
        patch("app.api.connectors.get_project", new=AsyncMock(return_value=_mock_project())),
        patch("app.api.connectors.get_connector", new=AsyncMock(return_value=_mock_connector())),
        patch("app.api.connectors.update_connector", new=AsyncMock(return_value=_mock_connector())),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.patch("/connectors/proj-1/conn-1", json={"is_active": False})
    assert resp.status_code == 200


@pytest.mark.anyio
async def test_delete_connector():
    with (
        patch("app.api.connectors.get_project", new=AsyncMock(return_value=_mock_project())),
        patch("app.api.connectors.get_connector", new=AsyncMock(return_value=_mock_connector())),
        patch("app.api.connectors.delete_connector", new=AsyncMock()),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.delete("/connectors/proj-1/conn-1")
    assert resp.status_code == 204


@pytest.mark.anyio
async def test_trigger_sync():
    with (
        patch("app.api.connectors.get_project", new=AsyncMock(return_value=_mock_project())),
        patch("app.api.connectors.get_connector", new=AsyncMock(return_value=_mock_connector())),
        patch("app.api.connectors.run_connector", new=AsyncMock(return_value="job-123")),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/connectors/proj-1/conn-1/sync")
    assert resp.status_code == 202
    assert resp.json()["job_id"] == "job-123"


@pytest.mark.anyio
@pytest.mark.parametrize("cfg,status", [
    ({"url": "https://github.com/acme/billing.git", "branch": "main"}, 201),
    ({"url": "git@github.com:acme/billing.git"}, 422),
    ({"url": "https://github.com/acme/billing.git", "branch": "--upload-pack=x"}, 422),
])
async def test_create_git_connector_checks_url_and_keeps_code(cfg, status):
    create = AsyncMock(return_value=_mock_connector())
    with (
        patch("app.api.connectors.get_project", new=AsyncMock(return_value=_mock_project())),
        patch("app.api.connectors.create_connector", new=create),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/connectors/proj-1", json={
                "connector_type": "git_repo", "config_json": json.dumps(cfg),
                "poll_interval": 15, "retention_days": 60,
            })
    assert resp.status_code == status
    if status == 201:
        # code is never archived, so no retention is stored
        assert create.call_args.args[4] is None
