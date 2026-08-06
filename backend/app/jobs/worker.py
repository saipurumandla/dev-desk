import asyncio
from dataclasses import replace
import structlog
from pathlib import Path
from app.jobs.store import JobStatus, list_incomplete_jobs, set_job_pages, update_job
from app.ingest.doc_chunker import chunk_document
from app.ingest.pdf_parser import page_count, parse_pdf
from app.ingest.upload_router import parse_upload
from app.ingest.cleaner import clean_text
from app.ingest.chunker import chunk_text
from app.ingest.hash_tracker import is_changed, record_hash
from app.embed.embedder import embed_texts
from app.store.vector_store import delete_source, upsert_chunks
from app.store.project_store import increment_document_count, get_project
from app.config import settings

log = structlog.get_logger(__name__)

_queue: asyncio.Queue = asyncio.Queue()


def enqueue(job_id: str, project_id: str, file_path: Path, original_name: str = "") -> None:
    _queue.put_nowait((job_id, project_id, file_path, original_name or file_path.name))


async def recover_jobs() -> None:
    incomplete = await list_incomplete_jobs()
    if not incomplete:
        return
    log.warning("recovering incomplete jobs on startup", count=len(incomplete))
    for job in incomplete:
        await update_job(job.id, JobStatus.failed, error="server restarted before completion")
    log.info("marked incomplete jobs as failed", count=len(incomplete))


async def run_worker() -> None:
    await recover_jobs()
    while True:
        job_id, project_id, file_path, original_name = await _queue.get()
        await _process(job_id, project_id, file_path, original_name)
        _queue.task_done()


async def _process(job_id: str, project_id: str, file_path: Path, original_name: str) -> None:
    await update_job(job_id, JobStatus.running)
    try:
        project = await get_project(project_id)
        if project is None:
            raise ValueError(f"project {project_id} not found")

        content = file_path.read_bytes()
        # same file name in two projects is two files
        hash_key = f"{project_id}/{original_name}"
        if not await is_changed(hash_key, content):
            log.debug("skipped unchanged file", job_id=job_id, file=original_name)
            await update_job(job_id, JobStatus.completed, processed_files=0)
            return

        suffix = Path(original_name).suffix.lower()
        # pdfs and notes are cut by headings, with page and section
        if suffix == ".pdf":
            source_type = "document"
            chunks = chunk_document(await _read_pdf(job_id, file_path), source=original_name)
        elif suffix == ".md":
            source_type = "note"
            text = file_path.read_text(encoding="utf-8", errors="replace")
            chunks = chunk_document([text], source=original_name, numbered=False)
        else:
            source_type, raw = parse_upload(file_path, original_name)
            chunks = chunk_text(clean_text(raw), source=original_name,
                                chunk_size=settings.chunk_size, overlap=settings.chunk_overlap)
        chunks = [replace(c, source_type=source_type) for c in chunks]
        embeddings = embed_texts([c.text for c in chunks])
        # a new version of the file replaces all of the old one
        delete_source(project.collection_name, original_name)
        upsert_chunks(project.collection_name, chunks, embeddings)
        await record_hash(hash_key, content)
        await increment_document_count(project_id)
        await update_job(job_id, JobStatus.completed, processed_files=1)
        log.debug("job completed", job_id=job_id, chunks=len(chunks))
    except Exception as exc:
        log.exception("job failed", job_id=job_id, error=str(exc))
        await update_job(job_id, JobStatus.failed, error=str(exc))
    finally:
        if file_path.exists():
            file_path.unlink(missing_ok=True)


async def _read_pdf(job_id: str, path: Path) -> list[str]:
    total = await asyncio.to_thread(page_count, path)
    await set_job_pages(job_id, 0, total)

    async def progress(done: int) -> None:
        await set_job_pages(job_id, done, total)

    parsed = await parse_pdf(path, progress)
    await set_job_pages(job_id, total, total, parsed.note)
    log.info("pdf read", job_id=job_id, pages=total, engine=parsed.engine)
    return parsed.pages
