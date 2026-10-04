from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.incidents import draft as draft_module
from app.incidents.draft import describe, draft_summary
from app.incidents.reports import init_reports_db

EVENTS = [
    {"kind": "commit", "time": "2026-09-05T09:55", "title": "retry without backoff", "detail": "Ana · billing", "files": ["app/worker.py"]},
    {"kind": "spike", "time": "2026-09-05T10:00", "end": "2026-09-05T10:10", "title": "error spike in worker",
     "detail": "55 lines in 5 min, usual 3", "service": "worker", "level": "error"},
]


def test_events_are_numbered_with_files_and_log_samples():
    assert describe(1, EVENTS[0], []) == "[1] 2026-09-05T09:55 commit: retry without backoff (Ana · billing)\nfiles: app/worker.py"
    text = describe(2, EVENTS[1], [f"ERROR timeout {i}" for i in range(9)])
    assert text.count("  ERROR timeout") == 5


async def test_draft_prompt_holds_every_event():
    seen = []

    async def fake_stream(messages, num_ctx):
        seen.append(messages)
        yield "## Summary\n"

    with patch.object(draft_module, "_stream", fake_stream):
        out = [t async for t in draft_summary("2026-09-05T09:00", "2026-09-05T11:00", EVENTS, {2: ["ERROR timeout"]})]
    assert out == ["## Summary\n"]
    user = seen[0][1]["content"]
    assert "[1] 2026-09-05T09:55 commit" in user and "[2] 2026-09-05T10:00 spike" in user and "  ERROR timeout" in user
    assert "Cite events as [N]" in seen[0][0]["content"]


@pytest.fixture
async def db(tmp_path, monkeypatch):
    monkeypatch.setattr("app.config.settings.db_path", tmp_path / "t.db")
    await init_reports_db()


async def call(method, path, project="p1", events=EVENTS, **kw):
    from app.api import incidents
    app = FastAPI()
    app.include_router(incidents.router)

    async def fake_draft(start, end, evs, logs):
        assert logs == {2: ["ERROR charge timeout"]}
        for t in ["## Summary\n", "Charges failed after [1]."]:
            yield t

    logs = MagicMock(return_value=[{"id": "a", "text": "level: ERROR\nmessage: charge timeout", "log_time": "2026-09-05T10:02:00"}])
    with patch.object(incidents, "get_project", AsyncMock(return_value=SimpleNamespace(id=project, collection_name="col"))), \
         patch.object(incidents, "timeline_events", AsyncMock(return_value=events)), \
         patch.object(incidents, "draft_summary", fake_draft), \
         patch.object(incidents, "log_chunks", logs):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            return await c.request(method, path, **kw)


async def test_draft_streams_and_needs_events(db):
    resp = await call("POST", "/incidents/p1/draft", json={"start": "2026-09-05T09:00", "end": "2026-09-05T11:00"})
    assert '"events": 2' in resp.text and "Charges failed after [1]." in resp.text and resp.text.rstrip().endswith("[DONE]")
    empty = await call("POST", "/incidents/p1/draft", events=[], json={"start": "a", "end": "b"})
    assert empty.status_code == 422


async def test_reports_are_saved_edited_and_kept_per_project(db):
    body = {"title": "Charge timeouts", "start": "2026-09-05T09:00", "end": "2026-09-05T11:00", "body": "## Summary\nedited by hand"}
    created = (await call("POST", "/incidents/p1/reports", json=body)).json()
    changed = (await call("PUT", f"/incidents/p1/reports/{created['id']}", json={**body, "body": "final"})).json()
    assert changed["body"] == "final" and changed["id"] == created["id"]
    assert [r["title"] for r in (await call("GET", "/incidents/p1/reports")).json()] == ["Charge timeouts"]
    other = await call("PUT", f"/incidents/p2/reports/{created['id']}", project="p2", json=body)
    assert other.status_code == 404
    assert (await call("GET", "/incidents/p2/reports", project="p2")).json() == []
