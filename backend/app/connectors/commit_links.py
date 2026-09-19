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


_DDL_EVENTS = (
    """CREATE TABLE IF NOT EXISTS repo_commits (
      project_id TEXT NOT NULL, repo TEXT NOT NULL, sha TEXT NOT NULL, committed_at TEXT NOT NULL,
      author TEXT NOT NULL, subject TEXT NOT NULL, files TEXT NOT NULL DEFAULT '[]',
      PRIMARY KEY (project_id, sha))""",
    """CREATE TABLE IF NOT EXISTS issue_events (
      project_id TEXT NOT NULL, repo TEXT NOT NULL, number INTEGER NOT NULL, title TEXT NOT NULL,
      state TEXT NOT NULL, created_at TEXT NOT NULL,
      PRIMARY KEY (project_id, repo, number))""",
)


async def init_commit_links_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(_DDL)
        for ddl in _DDL_EVENTS:
            await db.execute(ddl)
        await db.commit()


def utc(iso: str) -> str:
    # times come with offsets, the timeline is utc
    from app.incidents.buckets import parse_time
    t = parse_time(iso)
    return t.isoformat(timespec="seconds") if t else iso


async def record_commits(project_id: str, repo: str, commits: list[dict]) -> None:
    rows = [(project_id, repo, c["sha"], utc(c["date"]), c["author"], c["message"].split("\n", 1)[0][:200],
             json.dumps(c["files"][:200])) for c in commits]
    if rows:
        async with aiosqlite.connect(settings.db_path) as db:
            await db.executemany("INSERT OR REPLACE INTO repo_commits VALUES (?,?,?,?,?,?,?)", rows)
            await db.commit()


async def record_issues(project_id: str, metas: list[dict]) -> None:
    rows = [(project_id, m["github_repo"], int(m["github_number"]), m.get("github_title", ""), m.get("github_state", ""),
             utc(m["created_at"])) for m in metas if m.get("created_at")]
    if rows:
        async with aiosqlite.connect(settings.db_path) as db:
            await db.executemany("INSERT OR REPLACE INTO issue_events VALUES (?,?,?,?,?,?)", rows)
            await db.commit()


async def events_between(project_id: str, start: str, end: str) -> tuple[list[dict], list[dict]]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        q = "SELECT * FROM {} WHERE project_id = ? AND {} >= ? AND {} < ? ORDER BY {}"
        async with db.execute(q.format("repo_commits", *["committed_at"] * 3), (project_id, start, end)) as cur:
            commits = [{**dict(r), "files": json.loads(r["files"])} for r in await cur.fetchall()]
        async with db.execute(q.format("issue_events", *["created_at"] * 3), (project_id, start, end)) as cur:
            issues = [dict(r) for r in await cur.fetchall()]
    return commits, issues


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
