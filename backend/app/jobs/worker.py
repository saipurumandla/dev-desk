import asyncio
import logging
from pathlib import Path
from app.jobs.store import JobStatus, update_job
from app.ingest.loader import load_file
from app.ingest.cleaner import clean_text
from app.ingest.chunker import chunk_text
from app.ingest.hash_tracker import is_changed, record_hash
from app.embed.embedder import embed_texts
from app.store.vector_store import upsert_chunks
from app.store.project_store import increment_document_count, get_project
from app.config import settings

logger = logging.getLogger(__name__)

_queue: asyncio.Queue = asyncio.Queue()


def enqueue(job_id: str, project_id: str, file_path: Path) -> None:
    _queue.put_nowait((job_id, project_id, file_path))


async def run_worker() -> None:
    while True:
        job_id, project_id, file_path = await _queue.get()
        await _process(job_id, project_id, file_path)
        _queue.task_done()


async def _process(job_id: str, project_id: str, file_path: Path) -> None:
    await update_job(job_id, JobStatus.running)
    try:
        project = await get_project(project_id)
        if project is None:
            raise ValueError(f"project {project_id} not found")

        content = file_path.read_bytes()
        if not await is_changed(file_path.name, content):
            logger.debug("job %s skipped unchanged file %s", job_id, file_path.name)
            await update_job(job_id, JobStatus.completed, processed_files=0)
            return

        raw = load_file(file_path)
        cleaned = clean_text(raw)
        chunks = chunk_text(
            cleaned,
            source=file_path.name,
            chunk_size=settings.chunk_size,
            overlap=settings.chunk_overlap,
        )
        embeddings = embed_texts([c.text for c in chunks])
        upsert_chunks(project.collection_name, chunks, embeddings)
        await record_hash(file_path.name, content)
        await increment_document_count(project_id)
        await update_job(job_id, JobStatus.completed, processed_files=1)
        logger.debug("job %s completed %d chunks", job_id, len(chunks))
    except Exception as exc:
        logger.exception("job %s failed: %s", job_id, exc)
        await update_job(job_id, JobStatus.failed, error=str(exc))
    finally:
        if file_path.exists():
            file_path.unlink(missing_ok=True)
