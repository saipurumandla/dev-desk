import pytest
import respx
import httpx
from app.connectors.github import fetch_issues


@pytest.fixture
def mock_github():
    with respx.mock(base_url="https://api.github.com") as mock:
        yield mock


@pytest.mark.asyncio
async def test_fetch_issues_basic(mock_github):
    mock_github.get("/repos/acme/core/issues").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "number": 42,
                    "title": "Fix login bug",
                    "body": "Users cannot log in after password reset.",
                    "state": "open",
                    "labels": [{"name": "bug"}],
                    "updated_at": "2026-01-04T10:00:00Z",
                }
            ],
        )
    )
    results = await fetch_issues("acme", "core")
    assert len(results) == 1
    key, text, meta = results[0]
    assert key == "github:acme/core/issues/42"
    assert "Fix login bug" in text
    assert "bug" in text
    assert meta["github_number"] == "42"
    assert meta["github_repo"] == "acme/core"


@pytest.mark.asyncio
async def test_fetch_issues_skips_pull_requests(mock_github):
    mock_github.get("/repos/acme/core/issues").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"number": 1, "title": "PR", "body": "", "state": "open",
                 "labels": [], "updated_at": "", "pull_request": {"url": "..."}},
                {"number": 2, "title": "Real issue", "body": "desc", "state": "open",
                 "labels": [], "updated_at": ""},
            ],
        )
    )
    results = await fetch_issues("acme", "core")
    assert len(results) == 1
    assert "issues/2" in results[0][0]


@pytest.mark.asyncio
async def test_fetch_issues_empty(mock_github):
    mock_github.get("/repos/acme/core/issues").mock(
        return_value=httpx.Response(200, json=[])
    )
    results = await fetch_issues("acme", "core")
    assert results == []


@pytest.mark.asyncio
async def test_fetch_issues_since_param(mock_github):
    route = mock_github.get("/repos/acme/core/issues").mock(
        return_value=httpx.Response(200, json=[])
    )
    await fetch_issues("acme", "core", since="2026-01-01T00:00:00Z")
    assert route.called
    request = route.calls[0].request
    assert "since=2026-01-01T00%3A00%3A00Z" in str(request.url) or "since=" in str(request.url)


@pytest.mark.asyncio
async def test_fetch_issues_http_error(mock_github):
    mock_github.get("/repos/acme/core/issues").mock(
        return_value=httpx.Response(404, json={"message": "Not Found"})
    )
    with pytest.raises(httpx.HTTPStatusError):
        await fetch_issues("acme", "core")
