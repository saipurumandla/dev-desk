import uuid

import aiosqlite
from pydantic import BaseModel, Field

from app.config import settings

_DDL = """
CREATE TABLE IF NOT EXISTS incident_reports (
  id          TEXT PRIMARY KEY,
  project_id  TEXT NOT NULL,
  title       TEXT NOT NULL,
  start       TEXT NOT NULL,
  end_time    TEXT NOT NULL,
  body        TEXT NOT NULL,
  created_at  TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
)
"""


class ReportIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    start: str
    end: str
    body: str = Field(min_length=1, max_length=50000)


class Report(ReportIn):
    id: str
    created_at: str
    updated_at: str


async def init_reports_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(_DDL)
        await db.commit()


def _row(r) -> Report:
    return Report(id=r["id"], title=r["title"], start=r["start"], end=r["end_time"], body=r["body"],
                  created_at=r["created_at"], updated_at=r["updated_at"])


async def save_report(project_id: str, data: ReportIn, report_id: str | None = None) -> Report | None:
    async with aiosqlite.connect(settings.db_path) as db:
        if report_id:
            cur = await db.execute(
                "UPDATE incident_reports SET title=?, start=?, end_time=?, body=?, updated_at=datetime('now') "
                "WHERE id=? AND project_id=?", (data.title, data.start, data.end, data.body, report_id, project_id))
            if cur.rowcount == 0:
                return None
        else:
            report_id = str(uuid.uuid4())
            await db.execute("INSERT INTO incident_reports (id, project_id, title, start, end_time, body) VALUES (?,?,?,?,?,?)",
                             (report_id, project_id, data.title, data.start, data.end, data.body))
        await db.commit()
    return await get_report(project_id, report_id)


async def get_report(project_id: str, report_id: str) -> Report | None:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM incident_reports WHERE id=? AND project_id=?", (report_id, project_id)) as cur:
            r = await cur.fetchone()
    return _row(r) if r else None


async def list_reports(project_id: str) -> list[Report]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM incident_reports WHERE project_id=? ORDER BY start DESC", (project_id,)) as cur:
            return [_row(r) for r in await cur.fetchall()]
