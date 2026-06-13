import asyncio
import json
from datetime import timedelta
import structlog
from app.archive.store import archive_chunk
from app.connectors.models import ConnectorType, list_connectors
from app.store.project_store import list_projects
from app.store.vector_store import get_chunks_by_connector, delete_chunks
from app.timeutil import utc_now

log = structlog.get_logger(__name__)


async def archive_sweeper_loop() -> None:
    while True:
        await asyncio.sleep(3600)
        try:
            await sweep_expired_chunks()
        except Exception:
            log.exception("sweeper iteration failed")


async def sweep_expired_chunks() -> None:
    projects = await list_projects()
    total_archived = 0

    for project in projects:
        connectors = await list_connectors(project.id)
        for config in connectors:
            # code is the repo as it is now, it never gets old
            if config.retention_days is None or config.connector_type == ConnectorType.git_repo:
                continue
            cutoff = (
                utc_now() - timedelta(days=config.retention_days)
            ).isoformat()

            expired = get_chunks_by_connector(
                project.collection_name, config.id, cutoff
            )
            if not expired:
                continue

            for chunk in expired:
                meta = chunk["metadata"]
                await archive_chunk(
                    chunk_id=chunk["id"],
                    project_id=project.id,
                    connector_id=config.id,
                    source=meta.get("source", ""),
                    text=chunk["text"],
                    metadata=json.dumps(meta),
                    source_type=meta.get("source_type", "log"),
                    indexed_at=meta.get("indexed_at", ""),
                )

            chunk_ids = [c["id"] for c in expired]
            delete_chunks(project.collection_name, chunk_ids)
            total_archived += len(chunk_ids)
            log.info(
                "swept expired chunks",
                connector=config.id,
                count=len(chunk_ids),
                cutoff=cutoff,
            )

    if total_archived:
        log.info("sweep complete", total_archived=total_archived)
