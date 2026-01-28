import json
import pytest
from app.archive.store import (
    init_archive_db,
    archive_chunk,
    get_archived_chunk,
    list_archive_stats,
)


@pytest.fixture(autouse=True)
async def setup_db(tmp_path, monkeypatch):
    from app import config
    monkeypatch.setattr(config.settings, "db_path", tmp_path / "test.db")
    await init_archive_db()


@pytest.mark.asyncio
async def test_archive_and_retrieve():
    await archive_chunk(
        chunk_id="chunk-001",
        project_id="proj-1",
        connector_id="conn-1",
        source="github:acme/core/issues/42",
        text="Issue text here",
        metadata=json.dumps({"source_type": "ticket"}),
        source_type="ticket",
        indexed_at="2026-01-01T00:00:00",
    )
    chunk = await get_archived_chunk("chunk-001")
    assert chunk is not None
    assert chunk.id == "chunk-001"
    assert chunk.connector_id == "conn-1"
    assert chunk.source_type == "ticket"


@pytest.mark.asyncio
async def test_archive_idempotent():
    for _ in range(3):
        await archive_chunk(
            chunk_id="chunk-002",
            project_id="p1", connector_id="c1",
            source="s", text="t", metadata="{}",
            source_type="log", indexed_at="2026-01-01T00:00:00",
        )
    chunk = await get_archived_chunk("chunk-002")
    assert chunk is not None


@pytest.mark.asyncio
async def test_get_nonexistent_chunk():
    chunk = await get_archived_chunk("does-not-exist")
    assert chunk is None


@pytest.mark.asyncio
async def test_list_archive_stats():
    await archive_chunk("c1", "proj-1", "conn-A", "s", "t1", "{}", "log", "2026-01-01T00:00:00")
    await archive_chunk("c2", "proj-1", "conn-A", "s", "t2", "{}", "log", "2026-01-02T00:00:00")
    await archive_chunk("c3", "proj-1", "conn-B", "s", "t3", "{}", "log", "2026-01-03T00:00:00")

    stats = await list_archive_stats("proj-1")
    assert len(stats) == 2
    conn_a = next(s for s in stats if s["connector_id"] == "conn-A")
    assert conn_a["count"] == 2


@pytest.mark.asyncio
async def test_list_archive_stats_empty():
    stats = await list_archive_stats("proj-no-data")
    assert stats == []
