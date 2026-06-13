import asyncio
import json
import re
import shutil
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.connectors.models import (
    ConnectorType,
    ConnectorConfig,
    create_connector,
    get_connector,
    list_connectors,
    update_connector,
    delete_connector,
)
from app.config import settings
from app.connectors.git_repo import check_url
from app.connectors.progress import final_event, get_progress_queue
from app.connectors.runner import run_connector
from app.store.project_store import get_project

router = APIRouter(prefix="/connectors")
_BRANCH = re.compile(r"^(?!-)[A-Za-z0-9._/-]{1,200}$")


class ConnectorCreateRequest(BaseModel):
    connector_type: ConnectorType
    config_json: str
    poll_interval: int = 15
    retention_days: int | None = 60


class ConnectorPatchRequest(BaseModel):
    poll_interval: int | None = None
    retention_days: int | None = None
    is_active: bool | None = None
    config_json: str | None = None


async def _require_project(project_id: str):
    project = await get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="project not found")
    return project


async def _require_connector(connector_id: str) -> ConnectorConfig:
    config = await get_connector(connector_id)
    if config is None:
        raise HTTPException(status_code=404, detail="connector not found")
    return config


def _validate_create(req: ConnectorCreateRequest) -> None:
    if not (1 <= req.poll_interval <= 1440):
        raise HTTPException(status_code=422, detail="poll_interval must be 1–1440 minutes")
    if req.retention_days is not None and not (1 <= req.retention_days <= 3650):
        raise HTTPException(status_code=422, detail="retention_days must be 1–3650 or null")
    try:
        cfg = json.loads(req.config_json)
    except json.JSONDecodeError:
        raise HTTPException(status_code=422, detail="config_json must be valid JSON")
    if req.connector_type == ConnectorType.github_issues:
        owner = cfg.get("owner", "")
        repo = cfg.get("repo", "")
        import re
        pattern = re.compile(r"^[a-zA-Z0-9\-\.]+$")
        if not pattern.match(owner) or not pattern.match(repo):
            raise HTTPException(status_code=422, detail="owner and repo must be alphanumeric with hyphens/dots")
    if req.connector_type == ConnectorType.http_log:
        url = cfg.get("url", "")
        if not (url.startswith("http://") or url.startswith("https://")):
            raise HTTPException(status_code=422, detail="url must start with http:// or https://")
        method = cfg.get("method", "GET")
        if method not in ("GET", "POST"):
            raise HTTPException(status_code=422, detail="method must be GET or POST")
    if req.connector_type == ConnectorType.git_repo:
        try:
            check_url(cfg.get("url", ""))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        branch = cfg.get("branch") or ""
        if branch and not _BRANCH.match(branch):
            raise HTTPException(status_code=422, detail="branch has characters git does not allow")


@router.get("/{project_id}")
async def list_project_connectors(project_id: str) -> list[ConnectorConfig]:
    await _require_project(project_id)
    return await list_connectors(project_id)


@router.post("/{project_id}", status_code=201)
async def create_project_connector(
    project_id: str, req: ConnectorCreateRequest
) -> ConnectorConfig:
    await _require_project(project_id)
    _validate_create(req)
    keep = None if req.connector_type == ConnectorType.git_repo else req.retention_days
    return await create_connector(
        project_id, req.connector_type, req.config_json,
        req.poll_interval, keep,
    )


@router.patch("/{project_id}/{connector_id}")
async def patch_connector(
    project_id: str, connector_id: str, req: ConnectorPatchRequest
) -> ConnectorConfig:
    await _require_project(project_id)
    config = await _require_connector(connector_id)
    if config.project_id != project_id:
        raise HTTPException(status_code=404, detail="connector not found")
    updated = await update_connector(
        connector_id,
        poll_interval=req.poll_interval,
        retention_days=req.retention_days,
        is_active=req.is_active,
        config_json=req.config_json,
    )
    return updated


@router.delete("/{project_id}/{connector_id}", status_code=204)
async def remove_connector(project_id: str, connector_id: str) -> None:
    await _require_project(project_id)
    config = await _require_connector(connector_id)
    if config.project_id != project_id:
        raise HTTPException(status_code=404, detail="connector not found")
    await delete_connector(connector_id)
    shutil.rmtree(settings.repos_path / connector_id, ignore_errors=True)


@router.post("/{project_id}/{connector_id}/sync", status_code=202)
async def trigger_sync(project_id: str, connector_id: str) -> dict:
    await _require_project(project_id)
    config = await _require_connector(connector_id)
    if config.project_id != project_id:
        raise HTTPException(status_code=404, detail="connector not found")
    job_id = await run_connector(config)
    return {"job_id": job_id, "connector_id": connector_id}


@router.get("/{project_id}/{connector_id}/sync/{job_id}/stream")
async def stream_sync_progress(
    project_id: str, connector_id: str, job_id: str
) -> StreamingResponse:
    return StreamingResponse(
        _sse_generator(job_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def _sse_generator(job_id: str):
    while True:
        q = get_progress_queue(job_id)
        if q is None:
            last = final_event(job_id) or {"event": "done", "data": {}}
            yield f"event: {last['event']}\ndata: {json.dumps(last['data'])}\n\n"
            return
        try:
            event = await asyncio.wait_for(q.get(), timeout=30)
        except asyncio.TimeoutError:
            yield ": keepalive\n\n"
            continue
        yield f"event: {event['event']}\ndata: {json.dumps(event['data'])}\n\n"
        if event["event"] in ("done", "error"):
            return
