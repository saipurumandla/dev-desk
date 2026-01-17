import asyncio
import json
import time
from dataclasses import replace
from datetime import datetime
import structlog
from app.connectors.models import (
    ConnectorConfig,
    ConnectorType,
    create_run,
    finish_run,
    mark_polled,
)
from app.connectors.github import fetch_issues
from app.connectors.http_log import fetch_log_entries, entry_to_text
from app.ingest.cleaner import clean_text
from app.ingest.chunker import chunk_text
from app.ingest.hash_tracker import is_changed, record_hash
from app.embed.embedder import embed_texts
from app.store.vector_store import upsert_chunks
from app.store.project_store import get_project
from app.jobs.store import create_job, update_job, JobStatus
from app.config import settings

log = structlog.get_logger(__name__)

_progress_queues: dict[str, asyncio.Queue] = {}


def get_progress_queue(job_id: str) -> asyncio.Queue | None:
    return _progress_queues.get(job_id)


async def run_connector(config: ConnectorConfig) -> str:
    """Start a connector run and return the job_id. Runs asynchronously in background."""
    project = await get_project(config.project_id)
    if project is None:
        raise ValueError(f"project {config.project_id} not found")

    job = await create_job(config.project_id)
    await update_job(job.id, JobStatus.running)
    run = await create_run(config.id, job.id)

    q: asyncio.Queue = asyncio.Queue()
    _progress_queues[job.id] = q

    asyncio.create_task(
        _execute_run(config, project.collection_name, job.id, run.id, q)
    )
    return job.id


async def _execute_run(
    config: ConnectorConfig,
    collection_name: str,
    job_id: str,
    run_id: str,
    q: asyncio.Queue,
) -> None:
    start = time.monotonic()
    total_fetched = 0
    total_new = 0
    total_dup = 0
    indexed_at = datetime.utcnow().isoformat()

    try:
        await q.put({"event": "start", "data": {"job_id": job_id, "connector_id": config.id}})

        cfg = json.loads(config.config_json)

        if config.connector_type == ConnectorType.github_issues:
            items = await _fetch_github(config, cfg)
        else:
            items = await _fetch_http_log(config, cfg)

        for hash_key, text, extra_meta in items:
            total_fetched += 1
            content = text.encode()
            if not await is_changed(hash_key, content):
                total_dup += 1
                continue

            cleaned = clean_text(text)
            chunks = chunk_text(
                cleaned,
                source=hash_key,
                chunk_size=settings.chunk_size,
                overlap=settings.chunk_overlap,
            )
            connector_meta = {
                "connector_id": config.id,
                "indexed_at": indexed_at,
                **{k: str(v) for k, v in extra_meta.items()},
            }
            chunks = [replace(c, metadata={**c.metadata, **connector_meta}) for c in chunks]
            embeddings = embed_texts([c.text for c in chunks])
            upsert_chunks(collection_name, chunks, embeddings)
            await record_hash(hash_key, content)
            total_new += 1

            await q.put({
                "event": "progress",
                "data": {
                    "fetched": total_fetched,
                    "new": total_new,
                    "duplicate": total_dup,
                },
            })

        elapsed_ms = int((time.monotonic() - start) * 1000)
        await finish_run(run_id, total_fetched, total_new, total_dup)
        await mark_polled(config.id, "completed")
        await update_job(job_id, JobStatus.completed, processed_files=total_new)
        await q.put({
            "event": "done",
            "data": {"total": total_new, "ms": elapsed_ms},
        })
        log.info("connector run complete", connector=config.id, new=total_new, ms=elapsed_ms)

    except Exception as exc:
        log.exception("connector run failed", connector=config.id, error=str(exc))
        await finish_run(run_id, total_fetched, total_new, total_dup, error=str(exc))
        await mark_polled(config.id, "failed", error=str(exc))
        await update_job(job_id, JobStatus.failed, error=str(exc))
        await q.put({"event": "error", "data": {"message": str(exc)}})

    finally:
        _progress_queues.pop(job_id, None)


async def _fetch_github(
    config: ConnectorConfig, cfg: dict
) -> list[tuple[str, str, dict]]:
    owner = cfg.get("owner", "")
    repo = cfg.get("repo", "")
    state = cfg.get("state", "all")
    labels = cfg.get("labels") or []
    since = config.last_polled_at

    raw = await fetch_issues(owner, repo, state=state, labels=labels, since=since)

    new_since = datetime.utcnow().isoformat()
    cfg["since"] = new_since
    from app.connectors.models import update_connector
    await update_connector(config.id, config_json=json.dumps(cfg))

    return [(key, text, meta) for key, text, meta in raw]


async def _fetch_http_log(
    config: ConnectorConfig, cfg: dict
) -> list[tuple[str, str, dict]]:
    url = cfg.get("url", "")
    method = cfg.get("method", "GET")
    headers = cfg.get("headers") or {}
    cursor_field = cfg.get("cursor_field")
    cursor_value = cfg.get("cursor_value")

    items, new_cursor = await fetch_log_entries(
        url, method=method, headers=headers,
        cursor_field=cursor_field, cursor_value=cursor_value,
    )

    if new_cursor and cursor_field:
        cfg["cursor_value"] = new_cursor
        from app.connectors.models import update_connector
        await update_connector(config.id, config_json=json.dumps(cfg))

    return [(key, entry_to_text(entry), {}) for key, entry in items]
