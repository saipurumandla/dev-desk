import json
import uuid
import structlog
import aiosqlite
from pydantic import BaseModel, ConfigDict
from app.config import settings

log = structlog.get_logger(__name__)

_DDL = """
CREATE TABLE IF NOT EXISTS query_history (
    id                  TEXT PRIMARY KEY,
    project_id          TEXT NOT NULL,
    query               TEXT NOT NULL,
    answer              TEXT NOT NULL,
    source_ids          TEXT NOT NULL DEFAULT '[]',
    latency_ms          INTEGER NOT NULL DEFAULT 0,
    faithfulness_score  REAL,
    created_at          TEXT NOT NULL DEFAULT (datetime('now'))
)
"""


class QueryHistoryEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    project_id: str
    query: str
    answer: str
    source_ids: list[str]
    latency_ms: int
    faithfulness_score: float | None = None
    created_at: str


async def init_history_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(_DDL)
        await db.commit()


async def record_query(
    project_id: str,
    query: str,
    answer: str,
    source_ids: list[str],
    latency_ms: int,
    faithfulness_score: float | None = None,
) -> QueryHistoryEntry:
    entry_id = str(uuid.uuid4())
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "INSERT INTO query_history (id, project_id, query, answer, source_ids, latency_ms, faithfulness_score) "
            "VALUES (?,?,?,?,?,?,?)",
            (entry_id, project_id, query, answer, json.dumps(source_ids), latency_ms, faithfulness_score),
        )
        await db.commit()
    log.info("query recorded", project_id=project_id, latency_ms=latency_ms)
    return await get_entry(entry_id)


async def get_entry(entry_id: str) -> QueryHistoryEntry | None:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM query_history WHERE id = ?", (entry_id,)
        ) as cursor:
            row = await cursor.fetchone()
    if row is None:
        return None
    data = dict(row)
    data["source_ids"] = json.loads(data["source_ids"])
    return QueryHistoryEntry(**data)


async def list_history(project_id: str, limit: int = 50) -> list[QueryHistoryEntry]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM query_history WHERE project_id = ? ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (project_id, limit),
        ) as cursor:
            rows = await cursor.fetchall()
    result = []
    for row in rows:
        data = dict(row)
        data["source_ids"] = json.loads(data["source_ids"])
        result.append(QueryHistoryEntry(**data))
    return result
