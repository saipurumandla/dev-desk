import pytest
import respx
import httpx
from app.connectors.http_log import fetch_log_entries, entry_to_text


@pytest.fixture
def mock_endpoint():
    with respx.mock() as mock:
        yield mock


@pytest.mark.asyncio
async def test_fetch_list_response(mock_endpoint):
    mock_endpoint.get("https://logs.example.com/api/search").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"timestamp": "2026-01-09T10:00:00Z", "level": "INFO", "msg": "Started"},
                {"timestamp": "2026-01-09T10:01:00Z", "level": "ERROR", "msg": "Failed"},
            ],
        )
    )
    items, last_cursor = await fetch_log_entries(
        "https://logs.example.com/api/search",
        cursor_field="timestamp",
        cursor_value=None,
    )
    assert len(items) == 2
    assert last_cursor == "2026-01-09T10:01:00Z"
    key, entry = items[0]
    assert "logs.example.com" in key
    assert entry["level"] == "INFO"


@pytest.mark.asyncio
async def test_fetch_wrapped_data_key(mock_endpoint):
    mock_endpoint.get("https://logs.example.com/api/search").mock(
        return_value=httpx.Response(
            200,
            json={"data": [{"timestamp": "2026-01-09T09:00:00Z", "msg": "boot"}]},
        )
    )
    items, _ = await fetch_log_entries("https://logs.example.com/api/search")
    assert len(items) == 1


@pytest.mark.asyncio
async def test_fetch_post_method(mock_endpoint):
    route = mock_endpoint.post("https://logs.example.com/api/search").mock(
        return_value=httpx.Response(200, json=[])
    )
    items, _ = await fetch_log_entries(
        "https://logs.example.com/api/search", method="POST"
    )
    assert items == []
    assert route.called


@pytest.mark.asyncio
async def test_fetch_empty(mock_endpoint):
    mock_endpoint.get("https://logs.example.com/api/search").mock(
        return_value=httpx.Response(200, json=[])
    )
    items, cursor = await fetch_log_entries("https://logs.example.com/api/search")
    assert items == []
    assert cursor is None


@pytest.mark.asyncio
async def test_fetch_http_error(mock_endpoint):
    mock_endpoint.get("https://logs.example.com/api/search").mock(
        return_value=httpx.Response(500)
    )
    with pytest.raises(httpx.HTTPStatusError):
        await fetch_log_entries("https://logs.example.com/api/search")


def test_entry_to_text():
    entry = {"level": "ERROR", "msg": "disk full", "service": "api"}
    text = entry_to_text(entry)
    assert "level: ERROR" in text
    assert "msg: disk full" in text


@pytest.mark.asyncio
async def test_keys_without_cursor_are_stable(mock_endpoint):
    body = [{"level": "ERROR", "msg": "disk full"}, {"level": "INFO", "msg": "ok"}]
    mock_endpoint.get("https://logs.example.com/tail").mock(return_value=httpx.Response(200, json=body))
    first, _ = await fetch_log_entries("https://logs.example.com/tail")
    second, _ = await fetch_log_entries("https://logs.example.com/tail")
    assert [k for k, _ in first] == [k for k, _ in second]
    assert first[0][0] != first[1][0]
