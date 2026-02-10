import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _mock_project():
    from app.models.project import Project
    return Project(
        id="proj-1", name="test",
        collection_name="test-col",
        created_at="2026-02-04T00:00:00",
    )


def _mock_archived_chunk():
    from app.archive.store import ArchivedChunk
    return ArchivedChunk(
        id="chunk-001", project_id="proj-1",
        connector_id="conn-1",
        source="github:acme/core/issues/42",
        text="Issue text",
        metadata='{"source_type":"ticket"}',
        source_type="ticket",
        indexed_at="2026-01-01T00:00:00",
        archived_at="2026-02-01T00:00:00",
    )


@pytest.mark.anyio
async def test_get_archive_stats():
    stats = [{"connector_id": "conn-1", "count": 5, "oldest": "2026-01-01", "newest": "2026-01-31"}]
    with (
        patch("app.api.archive.get_project", new=AsyncMock(return_value=_mock_project())),
        patch("app.api.archive.list_archive_stats", new=AsyncMock(return_value=stats)),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/archive/proj-1")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["count"] == 5


@pytest.mark.anyio
async def test_get_archive_stats_project_not_found():
    with patch("app.api.archive.get_project", new=AsyncMock(return_value=None)):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/archive/bad-proj")
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_restore_chunk():
    with (
        patch("app.api.archive.get_project", new=AsyncMock(return_value=_mock_project())),
        patch("app.api.archive.get_archived_chunk", new=AsyncMock(return_value=_mock_archived_chunk())),
        patch("app.api.archive.embed_texts", return_value=[[0.1] * 768]),
        patch("app.api.archive.upsert_chunks"),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/archive/proj-1/chunk-001/restore")
    assert resp.status_code == 200
    assert resp.json()["restored"] is True


@pytest.mark.anyio
async def test_restore_chunk_not_found():
    with (
        patch("app.api.archive.get_project", new=AsyncMock(return_value=_mock_project())),
        patch("app.api.archive.get_archived_chunk", new=AsyncMock(return_value=None)),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/archive/proj-1/missing-chunk/restore")
    assert resp.status_code == 404
