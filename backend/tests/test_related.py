from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.related import router

LINKS = [
    {"sha": "b5597bf", "kind": "fixes", "subject": "load existing collection, fixes #12", "author": "Maya",
     "committed_at": "2026-05-20T15:30:00", "repo": "billing", "connector_id": "g1",
     "files": ["app/store.py", "docs/old.md"]},
]
METAS = [
    {"source": "billing/app/store.py", "symbol": "collection_for", "kind": "function", "start_line": "13", "end_line": "16", "language": "python"},
    {"source": "billing/app/store.py", "symbol": "get_client", "kind": "function", "start_line": "6", "end_line": "10", "language": "python"},
    {"source": "billing/app/store.py", "kind": "module", "start_line": "1", "end_line": "3", "language": "python"},
]


async def get(url, project=SimpleNamespace(id="p1", collection_name="col"), links=LINKS):
    app = FastAPI()
    app.include_router(router)
    lookup = MagicMock(return_value=METAS)
    with patch("app.api.related.get_project", AsyncMock(return_value=project)), \
         patch("app.api.related.links_for_issue", AsyncMock(return_value=links)), \
         patch("app.api.related.source_metadata", lookup):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            return await c.get(url), lookup


async def test_issue_shows_commits_and_the_functions_they_touched():
    resp, lookup = await get("/related/p1/issues/12")
    [commit] = resp.json()
    assert (commit["sha"], commit["kind"]) == ("b5597bf", "fixes")
    [file] = commit["files"]
    assert file["path"] == "app/store.py" and file["connector_id"] == "g1"
    assert [s["symbol"] for s in file["symbols"]] == ["get_client", "collection_for"]
    assert lookup.call_args.args == ("col", ["billing/app/store.py", "billing/docs/old.md"])


async def test_no_links_and_unknown_project():
    resp, _ = await get("/related/p1/issues/99", links=[])
    assert resp.json() == []
    resp, _ = await get("/related/nope/issues/12", project=None)
    assert resp.status_code == 404
