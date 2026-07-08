import json

import aiosqlite

from app.config import settings
from app.connectors.git_repo import issue_refs

_DDL = """
CREATE TABLE IF NOT EXISTS commit_links (
  project_id    TEXT NOT NULL,
  connector_id  TEXT NOT NULL,
  repo          TEXT NOT NULL,
  sha           TEXT NOT NULL,
  issue_number  INTEGER NOT NULL,
  kind          TEXT NOT NULL,
  committed_at  TEXT NOT NULL,
  author        TEXT NOT NULL,
  subject       TEXT NOT NULL,
  files         TEXT NOT NULL DEFAULT '[]',
  PRIMARY KEY (project_id, sha, issue_number)
)
"""


async def init_commit_links_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(_DDL)
        await db.commit()


async def record_commit_links(project_id: str, connector_id: str, repo: str, commits: list[dict]) -> int:
    rows = [
        (project_id, connector_id, repo, c["sha"], n, kind, c["date"], c["author"],
         c["message"].split("\n", 1)[0][:200], json.dumps(c["files"][:200]))
        for c in commits for n, kind in issue_refs(c["message"])
    ]
    if rows:
        async with aiosqlite.connect(settings.db_path) as db:
            await db.executemany("INSERT OR REPLACE INTO commit_links VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
            await db.commit()
    return len(rows)


async def links_for_issue(project_id: str, number: int) -> list[dict]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM commit_links WHERE project_id = ? AND issue_number = ? ORDER BY committed_at DESC",
            (project_id, number),
        ) as cur:
            rows = await cur.fetchall()
    return [{**dict(r), "files": json.loads(r["files"])} for r in rows]
