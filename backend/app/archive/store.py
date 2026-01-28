import uuid
from datetime import datetime
import aiosqlite
from pydantic import BaseModel, ConfigDict
from app.config import settings

_DDL = """
CREATE TABLE IF NOT EXISTS archived_chunks (
  id           TEXT PRIMARY KEY,
  project_id   TEXT NOT NULL,
  connector_id TEXT NOT NULL,
  source       TEXT NOT NULL,
  text         TEXT NOT NULL,
  metadata     TEXT NOT NULL DEFAULT '{}',
  source_type  TEXT NOT NULL,
  indexed_at   TEXT NOT NULL,
  archived_at  TEXT NOT NULL DEFAULT (datetime('now'))
)
"""


class ArchivedChunk(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    project_id: str
    connector_id: str
    source: str
    text: str
    metadata: str
    source_type: str
    indexed_at: str
    archived_at: str


async def init_archive_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(_DDL)
        await db.commit()


async def archive_chunk(
    chunk_id: str,
    project_id: str,
    connector_id: str,
    source: str,
    text: str,
    metadata: str,
    source_type: str,
    indexed_at: str,
) -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "INSERT OR IGNORE INTO archived_chunks "
            "(id, project_id, connector_id, source, text, metadata, source_type, indexed_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (chunk_id, project_id, connector_id, source, text, metadata, source_type, indexed_at),
        )
        await db.commit()


async def get_archived_chunk(chunk_id: str) -> ArchivedChunk | None:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM archived_chunks WHERE id = ?", (chunk_id,)
        ) as cur:
            row = await cur.fetchone()
    return ArchivedChunk(**dict(row)) if row else None


async def list_archive_stats(project_id: str) -> list[dict]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT connector_id, COUNT(*) as count, MIN(indexed_at) as oldest, "
            "MAX(indexed_at) as newest FROM archived_chunks WHERE project_id=? "
            "GROUP BY connector_id",
            (project_id,),
        ) as cur:
            rows = await cur.fetchall()
    return [dict(r) for r in rows]
