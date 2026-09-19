import asyncio
import json
import time
from dataclasses import replace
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
from app.connectors.git_repo import fetch_repo, repo_name
from app.connectors.commit_links import record_commit_links, record_commits, record_issues
from app.incidents.buckets import log_fields, record_logs
from app.connectors.progress import close_queue, open_queue
from app.ingest.cleaner import clean_text
from app.ingest.chunker import chunk_text
from app.ingest.code_chunker import chunk_code
from app.ingest.hash_tracker import is_changed, record_hash
from app.embed.embedder import embed_texts
from app.store.vector_store import delete_source, upsert_chunks
from app.store.project_store import get_project
from app.jobs.store import create_job, update_job, JobStatus
from app.config import settings
from app.timeutil import utc_now_iso

log = structlog.get_logger(__name__)

async def run_connector(config: ConnectorConfig) -> str:
    """Start a connector run and return the job_id. Runs asynchronously in background."""
    project = await get_project(config.project_id)
    if project is None:
        raise ValueError(f"project {config.project_id} not found")

    job = await create_job(config.project_id)
    await update_job(job.id, JobStatus.running)
    run = await create_run(config.id, job.id)

    q = open_queue(job.id)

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
    indexed_at = utc_now_iso()
    last: dict | None = None
    fresh_logs: list[dict] = []

    try:
        await q.put({"event": "start", "data": {"job_id": job_id, "connector_id": config.id}})

        cfg = json.loads(config.config_json)

        head = None
        if config.connector_type == ConnectorType.github_issues:
            items = await _fetch_github(config, cfg)
        elif config.connector_type == ConnectorType.git_repo:
            items, removed, head, new_commits = await fetch_repo(settings.repos_path / config.id, cfg)
            for key in removed:
                delete_source(collection_name, key)
            await record_commit_links(config.project_id, config.id, repo_name(cfg["url"]), new_commits)
            await record_commits(config.project_id, repo_name(cfg["url"]), new_commits)
        else:
            items = await _fetch_http_log(config, cfg)

        for hash_key, text, extra_meta in items:
            total_fetched += 1
            content = text.encode()
            # per project: one source can feed two projects
            seen_key = f"{config.project_id}/{hash_key}"
            if not await is_changed(seen_key, content):
                total_dup += 1
                continue

            extra_meta = dict(extra_meta)
            source_type = extra_meta.pop("source_type", None)
            if source_type == "code" and "path" in extra_meta:
                # code keeps its exact text and indentation
                path = extra_meta.get("path", hash_key)
                chunks = chunk_code(text.replace("\r\n", "\n"), source=hash_key, path=path)
            else:
                chunks = chunk_text(clean_text(text), source=hash_key,
                                    chunk_size=settings.chunk_size, overlap=settings.chunk_overlap)
            if source_type:
                chunks = [replace(c, source_type=source_type) for c in chunks]
            # an edited item can be shorter, drop its old parts first
            delete_source(collection_name, hash_key)
            connector_meta = {
                "connector_id": config.id,
                "indexed_at": indexed_at,
                **{k: str(v) for k, v in extra_meta.items()},
            }
            chunks = [replace(c, metadata={**c.metadata, **connector_meta}) for c in chunks]
            embeddings = embed_texts([c.text for c in chunks])
            upsert_chunks(collection_name, chunks, embeddings)
            await record_hash(seen_key, content)
            total_new += 1
            if "log_time" in extra_meta:
                fresh_logs.append(extra_meta)

            await q.put({
                "event": "progress",
                "data": {
                    "fetched": total_fetched,
                    "new": total_new,
                    "duplicate": total_dup,
                },
            })

        await record_logs(config.project_id, fresh_logs)
        await record_issues(config.project_id, [m for _, _, m in items if m.get("github_number")])
        if head:
            # only after every file is in, so a failed run is retried
            cfg["last_sha"] = head
            from app.connectors.models import update_connector
            await update_connector(config.id, config_json=json.dumps(cfg))

        elapsed_ms = int((time.monotonic() - start) * 1000)
        await finish_run(run_id, total_fetched, total_new, total_dup)
        await mark_polled(config.id, "completed")
        await update_job(job_id, JobStatus.completed, processed_files=total_new)
        last = {"event": "done", "data": {"total": total_new, "ms": elapsed_ms}}
        await q.put(last)
        log.info("connector run complete", connector=config.id, new=total_new, ms=elapsed_ms)

    except Exception as exc:
        log.exception("connector run failed", connector=config.id, error=str(exc))
        await finish_run(run_id, total_fetched, total_new, total_dup, error=str(exc))
        await mark_polled(config.id, "failed", error=str(exc))
        await update_job(job_id, JobStatus.failed, error=str(exc))
        last = {"event": "error", "data": {"message": str(exc)}}
        await q.put(last)

    finally:
        close_queue(job_id, last)


async def _fetch_github(
    config: ConnectorConfig, cfg: dict
) -> list[tuple[str, str, dict]]:
    owner = cfg.get("owner", "")
    repo = cfg.get("repo", "")
    state = cfg.get("state", "all")
    labels = cfg.get("labels") or []
    since = config.last_polled_at

    raw = await fetch_issues(owner, repo, state=state, labels=labels, since=since)

    new_since = utc_now_iso()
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

    return [(key, entry_to_text(entry), log_fields(entry)) for key, entry in items]
