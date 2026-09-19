import json
from datetime import datetime
import httpx
import structlog
from app.config import settings
from app.ingest.ticket_parser import TicketRecord

log = structlog.get_logger(__name__)

_GITHUB_API = "https://api.github.com"
_PER_PAGE = 100


def _build_headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    return headers


def _issue_to_record(issue: dict) -> TicketRecord:
    return TicketRecord(
        number=issue.get("number", 0),
        title=issue.get("title", ""),
        body=issue.get("body", "") or "",
        state=issue.get("state", "open"),
        labels=[lb.get("name", "") for lb in issue.get("labels", [])],
    )


def _format_record(r: TicketRecord) -> str:
    parts = [f"#{r.number} {r.title}", f"state: {r.state}"]
    if r.labels:
        parts.append(f"labels: {', '.join(r.labels)}")
    if r.body:
        parts.append(r.body)
    return "\n".join(parts)


async def fetch_issues(
    owner: str,
    repo: str,
    state: str = "all",
    labels: list[str] | None = None,
    since: str | None = None,
) -> list[tuple[str, str, dict]]:
    """Return list of (hash_key, formatted_text, metadata) tuples."""
    results: list[tuple[str, str, dict]] = []
    params: dict = {"state": state, "per_page": _PER_PAGE}
    if labels:
        params["labels"] = ",".join(labels)
    if since:
        params["since"] = since

    async with httpx.AsyncClient(headers=_build_headers(), timeout=30) as client:
        page = 1
        while True:
            params["page"] = page
            url = f"{_GITHUB_API}/repos/{owner}/{repo}/issues"
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            issues = resp.json()
            if not issues:
                break
            for issue in issues:
                if "pull_request" in issue:
                    continue  # skip PRs — issues endpoint returns both
                record = _issue_to_record(issue)
                key = f"github:{owner}/{repo}/issues/{record.number}"
                text = _format_record(record)
                meta = {
                    "github_number": str(record.number),
                    "github_state": record.state,
                    "github_repo": f"{owner}/{repo}",
                    "updated_at": issue.get("updated_at", ""),
                    "created_at": issue.get("created_at", ""),
                    "github_title": record.title[:200],
                }
                results.append((key, text, meta))
            if len(issues) < _PER_PAGE:
                break
            page += 1

    log.debug("github fetch complete", owner=owner, repo=repo, count=len(results))
    return results
