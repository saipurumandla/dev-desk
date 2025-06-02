import hashlib
import aiosqlite
from pathlib import Path
from app.config import settings

_DDL = """
CREATE TABLE IF NOT EXISTS file_hashes (
    path TEXT PRIMARY KEY,
    sha256 TEXT NOT NULL
)
"""


async def init_hash_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(_DDL)
        await db.commit()


def compute_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


async def is_changed(path: str, content: bytes) -> bool:
    current = compute_hash(content)
    async with aiosqlite.connect(settings.db_path) as db:
        async with db.execute(
            "SELECT sha256 FROM file_hashes WHERE path = ?", (path,)
        ) as cursor:
            row = await cursor.fetchone()
    return row is None or row[0] != current


async def record_hash(path: str, content: bytes) -> None:
    digest = compute_hash(content)
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "INSERT INTO file_hashes (path, sha256) VALUES (?,?) "
            "ON CONFLICT(path) DO UPDATE SET sha256=excluded.sha256",
            (path, digest),
        )
        await db.commit()
