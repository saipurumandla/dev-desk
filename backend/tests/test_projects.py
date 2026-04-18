import pytest
import pytest_asyncio
from unittest.mock import patch, AsyncMock
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_create_project():
    from app.models.project import Project
    mock_project = Project(
        id="abc",
        name="my-project",
        collection_name="my-project-abc12345",
        created_at="2024-07-15T10:00:00",
    )
    with patch("app.api.projects.create_project", new=AsyncMock(return_value=mock_project)):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/projects", json={"name": "my-project"})
    assert resp.status_code == 201
    assert resp.json()["name"] == "my-project"


@pytest.mark.anyio
async def test_get_project_not_found():
    with patch("app.api.projects.get_project", new=AsyncMock(return_value=None)):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/projects/nonexistent")
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_list_projects_empty():
    with patch("app.api.projects.list_projects", new=AsyncMock(return_value=[])):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/projects")
    assert resp.status_code == 200
    assert resp.json() == []


def test_slug_is_valid_chroma_name():
    import re
    from app.store.project_store import _slug
    pattern = re.compile(r"^[a-z0-9][a-z0-9._-]{1,510}[a-z0-9]$")
    for name in ["Billing API", "日本語", "---", "x" * 300, "a"]:
        assert pattern.match(_slug(name)), name
