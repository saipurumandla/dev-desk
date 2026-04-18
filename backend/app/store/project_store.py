import uuid
import re
import aiosqlite
from app.config import settings
from app.models.project import Project

_DDL = """
CREATE TABLE IF NOT EXISTS projects (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    collection_name TEXT NOT NULL UNIQUE,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    document_count  INTEGER NOT NULL DEFAULT 0,
    last_indexed_at TEXT
)
"""


async def init_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(_DDL)
        await db.commit()


def _slug(name: str) -> str:
    # chroma 1.x names: 3-512 chars, start with letter or digit
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60].strip("-")
    return f"{slug or 'project'}-{uuid.uuid4().hex[:8]}"


async def create_project(name: str, description: str = "") -> Project:
    project_id = str(uuid.uuid4())
    collection_name = _slug(name)
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "INSERT INTO projects (id, name, description, collection_name) VALUES (?,?,?,?)",
            (project_id, name, description, collection_name),
        )
        await db.commit()
    return await get_project(project_id)


async def get_project(project_id: str) -> Project | None:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ) as cursor:
            row = await cursor.fetchone()
    return Project(**dict(row)) if row else None


async def list_projects() -> list[Project]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM projects ORDER BY created_at DESC") as cursor:
            rows = await cursor.fetchall()
    return [Project(**dict(r)) for r in rows]


async def increment_document_count(project_id: str, delta: int = 1) -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "UPDATE projects SET document_count = document_count + ?, last_indexed_at = datetime('now') WHERE id = ?",
            (delta, project_id),
        )
        await db.commit()
