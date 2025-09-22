import pytest
from app.history.store import record_query, get_entry, list_history, init_history_db


@pytest.fixture(autouse=True)
async def setup_db(tmp_path, monkeypatch):
    from app import config
    monkeypatch.setattr(config.settings, "db_path", tmp_path / "test.db")
    await init_history_db()


async def test_record_and_retrieve():
    entry = await record_query(
        project_id="proj-1",
        query="what is 404",
        answer="404 means not found",
        source_ids=["id1", "id2"],
        latency_ms=120,
        faithfulness_score=0.85,
    )
    assert entry.id is not None
    assert entry.project_id == "proj-1"
    assert entry.source_ids == ["id1", "id2"]
    assert entry.faithfulness_score == pytest.approx(0.85)


async def test_get_entry_not_found():
    result = await get_entry("nonexistent")
    assert result is None


async def test_list_history_ordered():
    for i in range(3):
        await record_query("proj-2", f"query {i}", f"answer {i}", [], 100)
    entries = await list_history("proj-2")
    assert len(entries) == 3
    queries = {e.query for e in entries}
    assert queries == {"query 0", "query 1", "query 2"}


async def test_list_history_scoped_to_project():
    await record_query("proj-a", "q", "a", [], 50)
    await record_query("proj-b", "q", "a", [], 50)
    assert len(await list_history("proj-a")) == 1
    assert len(await list_history("proj-b")) == 1


async def test_list_history_empty():
    assert await list_history("no-such-project") == []


async def test_faithfulness_none_stored():
    entry = await record_query("proj-3", "q", "a", [], 10)
    assert entry.faithfulness_score is None
