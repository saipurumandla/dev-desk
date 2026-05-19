import json
import hashlib
import structlog
import httpx

log = structlog.get_logger(__name__)

_PER_PAGE = 500



def _digest(entry: dict) -> str:
    return hashlib.sha256(json.dumps(entry, sort_keys=True, default=str).encode()).hexdigest()[:16]


async def fetch_log_entries(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    cursor_field: str | None = None,
    cursor_value: str | None = None,
) -> tuple[list[tuple[str, dict]], str | None]:
    """Fetch log entries from a paginated JSON endpoint.

    Returns (items, new_cursor_value) where each item is (hash_key, raw_dict).
    """
    params: dict = {}
    if cursor_field and cursor_value:
        params[cursor_field] = cursor_value

    req_headers = dict(headers or {})

    async with httpx.AsyncClient(timeout=30) as client:
        if method.upper() == "POST":
            resp = await client.post(url, headers=req_headers, json=params or None)
        else:
            resp = await client.get(url, headers=req_headers, params=params or None)
        resp.raise_for_status()
        data = resp.json()

    entries = data if isinstance(data, list) else data.get("data", data.get("results", []))
    if not isinstance(entries, list):
        entries = []

    items: list[tuple[str, dict]] = []
    last_cursor: str | None = cursor_value

    for entry in entries:
        if not isinstance(entry, dict):
            continue
        cursor_val = str(entry.get(cursor_field, "")) if cursor_field else ""
        # no cursor: key on content, so repeats are found
        key = f"{url}:{cursor_val}" if cursor_val else f"{url}:{_digest(entry)}"
        items.append((key, entry))
        if cursor_field and cursor_val:
            last_cursor = cursor_val

    log.debug("http log fetch complete", url=url, count=len(items))
    return items, last_cursor


def entry_to_text(entry: dict) -> str:
    parts = []
    for k, v in entry.items():
        parts.append(f"{k}: {v}")
    return "\n".join(parts)
