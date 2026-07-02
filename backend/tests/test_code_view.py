from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.code import router
from app.connectors.models import ConnectorConfig, ConnectorType
from app.llm.generator import _build_messages
from app.models.chunk import Chunk


def conn(kind=ConnectorType.git_repo, project="p1"):
    return ConnectorConfig(id="g1", project_id=project, connector_type=kind, config_json="{}",
                           poll_interval=15, created_at="2026-06-01")


@pytest.fixture
def clone(tmp_path, monkeypatch):
    monkeypatch.setattr("app.config.settings.repos_path", tmp_path)
    root = tmp_path / "g1"
    (root / "app").mkdir(parents=True)
    (root / "app" / "worker.py").write_text("\n".join(f"line {i}" for i in range(1, 41)))
    (root / ".git").mkdir()
    (root / ".git" / "config").write_text("[core]")
    (tmp_path / "secret.txt").write_text("nope")
    return root


async def get(url, connector=None):
    app = FastAPI()
    app.include_router(router)
    with patch("app.api.code.get_connector", AsyncMock(return_value=connector or conn())):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            return await c.get(url)


async def test_lines_with_context(clone):
    body = (await get("/code/p1/g1?path=app/worker.py&start=10&end=12&context=3")).json()
    assert body["first_line"] == 7 and body["lines"][0] == "line 7" and body["lines"][-1] == "line 15"
    assert (body["start_line"], body["end_line"]) == (10, 12)


async def test_context_stops_at_file_edges(clone):
    body = (await get("/code/p1/g1?path=app/worker.py&start=1&end=2&context=8")).json()
    assert body["first_line"] == 1 and len(body["lines"]) == 10
    body = (await get("/code/p1/g1?path=app/worker.py&start=39&end=40&context=8")).json()
    assert body["lines"][-1] == "line 40"


@pytest.mark.parametrize("path", ["../secret.txt", "app/../../secret.txt", ".git/config", "/etc/passwd", "app/missing.py"])
async def test_paths_outside_the_clone_are_refused(clone, path):
    assert (await get(f"/code/p1/g1?path={path}&start=1&end=1")).status_code == 404


async def test_other_projects_and_non_git_connectors_are_refused(clone):
    assert (await get("/code/p2/g1?path=app/worker.py&start=1&end=1")).status_code == 404
    assert (await get("/code/p1/g1?path=app/worker.py&start=1&end=1", conn(ConnectorType.http_log))).status_code == 404


def test_prompt_numbers_code_lines_and_names_the_place():
    code = Chunk(id="a", text="def process(job):\n    return job", source="billing/app/worker.py", chunk_idx=0,
                 source_type="code", metadata={"path": "app/worker.py", "start_line": "9", "end_line": "10",
                                               "kind": "function", "symbol": "process"})
    doc = Chunk(id="b", text="restart it", source="runbook.md", chunk_idx=0)
    system, user = _build_messages("where?", [code, doc])
    assert "`path:line`" in system["content"]
    assert "[1] (code: app/worker.py:9-10, function process)\n9 | def process(job):\n10 |     return job" in user["content"]
    assert "[2] (source: runbook.md)\nrestart it" in user["content"]
