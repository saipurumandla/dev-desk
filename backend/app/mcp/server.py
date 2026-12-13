import os
import uuid
from typing import Any

import httpx
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from app.config import settings
from app.mcp.grants import Grant, find

READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


class GrantVerifier:
    async def verify_token(self, token: str) -> AccessToken | None:
        g = find(token)
        if g is None:
            return None
        return AccessToken(token=token, client_id=g.name, scopes=g.scopes, claims={"projects": g.projects})


def current_grant() -> Grant | None:
    # http: bearer token; stdio: MCP_TOKEN of the process
    tok = get_access_token()
    if tok is not None:
        return Grant(tok.client_id, list((tok.claims or {}).get("projects", [])), list(tok.scopes))
    return find(os.environ.get("MCP_TOKEN"))


def need(project_id: str, scope: str) -> None:
    g = current_grant()
    if g is None or not g.allows(project_id, scope):
        # same answer for "no such project" and "not yours"
        raise ValueError(f"project {project_id} not found or not allowed for {scope}")


async def backend(method: str, path: str, **kw) -> Any:
    headers = {"X-API-Key": settings.api_key} if settings.api_key else {}
    async with httpx.AsyncClient(base_url=settings.mcp_backend_url, headers=headers, timeout=60) as c:
        resp = await c.request(method, path, **kw)
    if resp.status_code >= 400:
        raise ValueError(f"devdesk answered {resp.status_code}: {resp.text[:200]}")
    return resp.json()


def place(c: dict) -> str:
    if c.get("path") and c.get("start_line"):
        return f"{c['path']}:{c['start_line']}-{c['end_line']}"
    if c.get("page"):
        return f"page {c['page']}" + (f", {c['section']}" if c.get("section") else "")
    return c.get("section") or f"part {c['chunk_idx'] + 1}"


def build(http_url: str | None = None) -> MCPServer:
    auth = None
    if http_url:
        # tokens are ours and opaque, GrantVerifier checks them
        auth = AuthSettings(issuer_url=http_url, resource_server_url=f"{http_url}/mcp", validate_token_resource=False)
    mcp = MCPServer("devdesk", instructions="Read-only search over DevDesk projects: docs, logs, issues, code, incidents.",
                    token_verifier=GrantVerifier() if http_url else None, auth=auth)

    @mcp.tool(annotations=READ_ONLY)
    async def list_projects() -> list[dict]:
        """Projects this token can read."""
        g = current_grant()
        if g is None:
            raise ValueError("no valid token")
        return [{"id": p["id"], "name": p["name"]} for p in await backend("GET", "/projects") if g.sees(p["id"])]

    @mcp.tool(annotations=READ_ONLY)
    async def search(project_id: str, query: str, source_type: str | None = None, top_k: int = 5) -> list[dict]:
        """Search one project. source_type: document, log, ticket, note or code."""
        need(project_id, "search")
        body = {"query": query, "collection": project_id, "top_k": max(1, min(top_k, 20))}
        if source_type:
            body["source_type"] = source_type
        hits = await backend("POST", "/retrieve", json=body)
        return [{"source": h["source"], "part": h["chunk_idx"], "where": place(h), "type": h["source_type"],
                 "text": h["text"][:2000]} for h in hits]

    @mcp.tool(annotations=READ_ONLY)
    async def get_chunk(project_id: str, source: str, part: int) -> dict:
        """The full text of one part of a source, as returned by search."""
        need(project_id, "search")
        for c in await backend("GET", f"/documents/{project_id}", params={"source": source}):
            if c["chunk_idx"] == part:
                return {"source": source, "part": part, "where": place(c), "text": c["text"]}
        raise ValueError(f"no part {part} in {source}")

    @mcp.tool(annotations=READ_ONLY)
    async def incident_timeline(project_id: str, start: str, end: str) -> list[dict]:
        """Log spikes, commits and new issues between two ISO times, UTC unless they have an offset."""
        need(project_id, "incidents")
        return await backend("GET", f"/incidents/{project_id}/timeline", params={"start": start, "end": end})

    @mcp.tool(annotations=READ_ONLY)
    async def incident_reports(project_id: str) -> list[dict]:
        """Saved incident reports of a project, newest window first, without the text."""
        need(project_id, "incidents")
        rows = await backend("GET", f"/incidents/{project_id}/reports")
        return [{k: r[k] for k in ("id", "title", "start", "end", "updated_at")} for r in rows]

    @mcp.tool(annotations=READ_ONLY)
    async def get_incident_report(project_id: str, report_id: str) -> dict:
        """One saved incident report with its text, as people edited it."""
        need(project_id, "incidents")
        # goes into the url path, so no "../" tricks
        report_id = str(uuid.UUID(report_id))
        return await backend("GET", f"/incidents/{project_id}/reports/{report_id}")

    return mcp
