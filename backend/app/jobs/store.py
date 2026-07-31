import uuid
from enum import Enum
import aiosqlite
from pydantic import BaseModel, ConfigDict
from app.config import settings

_DDL = """
CREATE TABLE IF NOT EXISTS ingestion_jobs (
    id              TEXT PRIMARY KEY,
    project_id      TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'pending',
    total_files     INTEGER NOT NULL DEFAULT 0,
    processed_files INTEGER NOT NULL DEFAULT 0,
    error           TEXT,
    started_at      TEXT,
    completed_at    TEXT
)
"""


class JobStatus(str, Enum):
    pending   = "pending"
    running   = "running"
    completed = "completed"
    failed    = "failed"


class IngestionJob(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    project_id: str
    status: JobStatus
    total_files: int
    processed_files: int
    error: str | None = None
    started_at: str | None = None
    completed_at: str | None = None
    pages_total: int = 0
    pages_done: int = 0
    note: str | None = None


_NEW_COLUMNS = ("pages_total INTEGER NOT NULL DEFAULT 0", "pages_done INTEGER NOT NULL DEFAULT 0", "note TEXT")


async def init_jobs_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(_DDL)
        for column in _NEW_COLUMNS:
            try:
                await db.execute(f"ALTER TABLE ingestion_jobs ADD COLUMN {column}")
            except aiosqlite.OperationalError:
                pass  # already there
        await db.commit()


async def set_job_pages(job_id: str, done: int, total: int, note: str | None = None) -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "UPDATE ingestion_jobs SET pages_done=?, pages_total=?, note=COALESCE(?, note) WHERE id=?",
            (done, total, note, job_id),
        )
        await db.commit()


async def create_job(project_id: str, total_files: int = 1) -> IngestionJob:
    job_id = str(uuid.uuid4())
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "INSERT INTO ingestion_jobs (id, project_id, total_files) VALUES (?,?,?)",
            (job_id, project_id, total_files),
        )
        await db.commit()
    return await get_job(job_id)


async def get_job(job_id: str) -> IngestionJob | None:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM ingestion_jobs WHERE id = ?", (job_id,)
        ) as cursor:
            row = await cursor.fetchone()
    return IngestionJob(**dict(row)) if row else None


async def list_incomplete_jobs() -> list[IngestionJob]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM ingestion_jobs WHERE status IN (?,?)",
            (JobStatus.pending.value, JobStatus.running.value),
        ) as cursor:
            rows = await cursor.fetchall()
    return [IngestionJob(**dict(r)) for r in rows]


async def update_job(
    job_id: str,
    status: JobStatus,
    processed_files: int | None = None,
    error: str | None = None,
) -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        if status == JobStatus.running:
            await db.execute(
                "UPDATE ingestion_jobs SET status=?, started_at=datetime('now') WHERE id=?",
                (status.value, job_id),
            )
        elif status in (JobStatus.completed, JobStatus.failed):
            await db.execute(
                "UPDATE ingestion_jobs SET status=?, processed_files=COALESCE(?,processed_files), "
                "error=?, completed_at=datetime('now') WHERE id=?",
                (status.value, processed_files, error, job_id),
            )
        else:
            await db.execute(
                "UPDATE ingestion_jobs SET status=? WHERE id=?",
                (status.value, job_id),
            )
        await db.commit()
