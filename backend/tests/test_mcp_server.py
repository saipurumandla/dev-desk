import json
import stat

import pytest
from mcp.client.client import Client
from starlette.testclient import TestClient

from app.mcp import server as srv
from app.mcp.grants import find, new_token
from app.mcp.server import build

REPORT = "5f0c1e2a-7d3b-4c1a-9e8f-2b6d4a1c3e70"
PROJECTS = [{"id": "p-billing", "name": "billing"}, {"id": "p-infra", "name": "infra"}]


@pytest.fixture
def tokens(tmp_path, monkeypatch):
    path = tmp_path / "mcp_tokens.json"
    monkeypatch.setattr("app.config.settings.mcp_tokens_path", path)
    return {
        "billing": new_token("billing-reader", ["p-billing"], ["search", "incidents"]),
        "search_only": new_token("search-only", ["p-billing"], ["search"]),
        "infra": new_token("infra-reader", ["p-infra"], ["search", "incidents"]),
        "all": new_token("admin-read", ["*"], ["search"]),
        "path": path,
    }


@pytest.fixture
def fake_backend(monkeypatch):
    calls = []

    async def backend(method, path, **kw):
        calls.append((method, path, kw))
        if path == "/projects":
            return PROJECTS
        if path == "/retrieve":
            return [{"source": "runbook.md", "chunk_idx": 0, "source_type": "note", "text": "restart it", "section": "Restart"}]
        if path.endswith("/reports"):
            return [{"id": "r1", "title": "worker retries", "start": "2026-09-05T10:00", "end": "2026-09-05T11:00",
                     "body": "long text", "created_at": "x", "updated_at": "2026-09-06 08:00:00"}]
        if "/reports/" in path:
            return {"id": "r1", "title": "worker retries", "body": "## Summary\nretry without backoff [1]"}
        if path.startswith("/documents/"):
            return [{"source": "runbook.md", "chunk_idx": 0, "text": "full text", "section": "Restart"}]
        return [{"kind": "spike", "time": "2026-09-05T10:00"}]

    monkeypatch.setattr(srv, "backend", backend)
    return calls


async def call(token, tool, args, monkeypatch):
    # stdio: the process token comes from MCP_TOKEN
    monkeypatch.setenv("MCP_TOKEN", token)
    async with Client(build()) as c:
        result = await c.call_tool(tool, args)
    body = " ".join(getattr(x, "text", "") for x in result.content)
    return result.is_error, body


def test_tokens_are_stored_hashed_and_private(tokens):
    raw = tokens["path"].read_text()
    assert tokens["billing"] not in raw and tokens["billing"].startswith("dd_")
    assert stat.S_IMODE(tokens["path"].stat().st_mode) == 0o600
    assert find(tokens["billing"]).projects == ["p-billing"]
    assert find("dd_made_up") is None and find("") is None
    with pytest.raises(ValueError):
        new_token("x", ["p-billing"], ["delete"])
    new_token("billing-reader", ["p-infra"], ["search"])  # same name replaces
    assert find(tokens["billing"]) is None
    assert len(json.loads(raw)["tokens"]) == 4


async def test_every_tool_is_read_only(tokens):
    tools = await build().list_tools()
    assert {t.name for t in tools} == {"list_projects", "search", "get_chunk", "incident_timeline",
                                         "incident_reports", "get_incident_report"}
    assert all(t.annotations.read_only_hint and t.annotations.destructive_hint is False for t in tools)


async def test_projects_are_kept_apart(tokens, fake_backend, monkeypatch):
    ok, body = await call(tokens["billing"], "list_projects", {}, monkeypatch)
    assert not ok and "p-billing" in body and "p-infra" not in body
    err, body = await call(tokens["infra"], "search", {"project_id": "p-billing", "query": "restart"}, monkeypatch)
    assert err
    err2, _ = await call(tokens["infra"], "search", {"project_id": "p-does-not-exist", "query": "x"}, monkeypatch)
    assert err2
    # refused calls never reach devdesk
    assert [c for c in fake_backend if c[1] == "/retrieve"] == []
    err, body = await call(tokens["billing"], "search", {"project_id": "p-billing", "query": "restart", "top_k": 99}, monkeypatch)
    assert not err and "Restart" in body
    assert fake_backend[-1][2]["json"]["top_k"] == 20  # capped


async def test_scopes_limit_what_a_token_can_do(tokens, fake_backend, monkeypatch):
    window = {"project_id": "p-billing", "start": "2026-09-05T08:00", "end": "2026-09-05T12:00"}
    err, _ = await call(tokens["search_only"], "incident_timeline", window, monkeypatch)
    assert err
    err, body = await call(tokens["billing"], "incident_timeline", window, monkeypatch)
    assert not err and "spike" in body
    err, body = await call(tokens["all"], "get_chunk", {"project_id": "p-infra", "source": "runbook.md", "part": 0}, monkeypatch)
    assert not err and "full text" in body
    err, _ = await call("dd_wrong", "list_projects", {}, monkeypatch)
    assert err


def test_http_needs_a_valid_bearer_token(tokens):
    app = build("http://127.0.0.1:8790").streamable_http_app()
    init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}
    headers = {"Accept": "application/json, text/event-stream"}
    with TestClient(app, base_url="http://127.0.0.1:8790") as http:
        assert http.post("/mcp", json=init, headers=headers).status_code == 401
        assert http.post("/mcp", json=init, headers={**headers, "Authorization": "Bearer dd_wrong"}).status_code == 401
        ok = http.post("/mcp", json=init, headers={**headers, "Authorization": f"Bearer {tokens['billing']}"})
        assert ok.status_code == 200
    # another host name is refused: dns rebinding guard
    other = build("http://127.0.0.1:8790").streamable_http_app()
    with TestClient(other, base_url="http://evil.example") as http:
        assert http.post("/mcp", json=init, headers={**headers, "Authorization": f"Bearer {tokens['billing']}"}).status_code == 421


async def test_saved_reports_need_incidents_scope(tokens, fake_backend, monkeypatch):
    err, _ = await call(tokens["search_only"], "incident_reports", {"project_id": "p-billing"}, monkeypatch)
    assert err
    err, _ = await call(tokens["infra"], "get_incident_report", {"project_id": "p-billing", "report_id": REPORT}, monkeypatch)
    assert err
    assert [c for c in fake_backend if "/reports" in c[1]] == []
    err, body = await call(tokens["billing"], "incident_reports", {"project_id": "p-billing"}, monkeypatch)
    assert not err and "worker retries" in body and "long text" not in body
    err, body = await call(tokens["billing"], "get_incident_report", {"project_id": "p-billing", "report_id": REPORT}, monkeypatch)
    assert not err and "retry without backoff" in body
    assert fake_backend[-1][1] == f"/incidents/p-billing/reports/{REPORT}"
    err, _ = await call(tokens["billing"], "get_incident_report", {"project_id": "p-billing", "report_id": "../../projects"}, monkeypatch)
    assert err and fake_backend[-1][1] == f"/incidents/p-billing/reports/{REPORT}"
