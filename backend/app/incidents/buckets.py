from collections import Counter
from datetime import UTC, datetime

import aiosqlite

from app.config import settings

BUCKET_MINUTES = 5
_DDL = """
CREATE TABLE IF NOT EXISTS log_buckets (
  project_id  TEXT NOT NULL,
  service     TEXT NOT NULL,
  level       TEXT NOT NULL,
  bucket      TEXT NOT NULL,
  count       INTEGER NOT NULL,
  PRIMARY KEY (project_id, service, level, bucket)
)
"""
_TIME = ("timestamp", "@timestamp", "time", "ts", "date")
_LEVEL = ("level", "severity", "lvl", "loglevel")
_SERVICE = ("service", "app", "source", "logger", "component")


async def init_buckets_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(_DDL)
        await db.commit()


def parse_time(value) -> datetime | None:
    if isinstance(value, (int, float)):
        # seconds or milliseconds since 1970
        return datetime.fromtimestamp(value / 1000 if value > 1e11 else value, UTC).replace(tzinfo=None)
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        t = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return t.astimezone(UTC).replace(tzinfo=None) if t.tzinfo else t


def _first(entry: dict, names: tuple[str, ...]):
    lower = {k.lower(): v for k, v in entry.items()}
    return next((lower[n] for n in names if lower.get(n) not in (None, "")), None)


def log_fields(entry: dict) -> dict:
    t = parse_time(_first(entry, _TIME))
    if t is None:
        return {}
    level = str(_first(entry, _LEVEL) or "info").lower()
    level = {"warn": "warning", "err": "error", "fatal": "critical"}.get(level, level)
    return {"log_time": t.isoformat(timespec="seconds"), "level": level,
            "service": str(_first(entry, _SERVICE) or "unknown")}


def bucket_of(t: datetime) -> str:
    return t.replace(minute=t.minute - t.minute % BUCKET_MINUTES, second=0, microsecond=0).isoformat(timespec="minutes")


async def record_logs(project_id: str, logs: list[dict]) -> None:
    counts = Counter((m["service"], m["level"], bucket_of(datetime.fromisoformat(m["log_time"]))) for m in logs)
    if not counts:
        return
    async with aiosqlite.connect(settings.db_path) as db:
        await db.executemany(
            "INSERT INTO log_buckets VALUES (?,?,?,?,?) ON CONFLICT (project_id, service, level, bucket) "
            "DO UPDATE SET count = count + excluded.count",
            [(project_id, s, lv, b, n) for (s, lv, b), n in counts.items()],
        )
        await db.commit()


async def series(project_id: str, start: str, end: str) -> list[dict]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT service, level, bucket, count FROM log_buckets WHERE project_id = ? AND bucket >= ? AND bucket < ? "
            "ORDER BY bucket", (project_id, start, end),
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]


_DDL_RULES = """
CREATE TABLE IF NOT EXISTS spike_rules (
  project_id  TEXT NOT NULL,
  service     TEXT NOT NULL,
  window      INTEGER NOT NULL,
  z           REAL NOT NULL,
  min_count   INTEGER NOT NULL,
  PRIMARY KEY (project_id, service)
)
"""


async def init_rules_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(_DDL_RULES)
        await db.commit()


async def get_rules(project_id: str) -> dict[str, dict]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM spike_rules WHERE project_id = ?", (project_id,)) as cur:
            return {r["service"]: {"window": r["window"], "z": r["z"], "min_count": r["min_count"]} for r in await cur.fetchall()}


async def set_rule(project_id: str, service: str, window: int, z: float, min_count: int) -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute("INSERT OR REPLACE INTO spike_rules VALUES (?,?,?,?,?)", (project_id, service, window, z, min_count))
        await db.commit()
