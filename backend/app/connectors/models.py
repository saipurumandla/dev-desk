import uuid
from enum import Enum
from datetime import datetime
import aiosqlite
from pydantic import BaseModel, ConfigDict
from app.config import settings

_DDL_CONNECTOR_CONFIGS = """
CREATE TABLE IF NOT EXISTS connector_configs (
  id               TEXT PRIMARY KEY,
  project_id       TEXT NOT NULL,
  connector_type   TEXT NOT NULL,
  config_json      TEXT NOT NULL DEFAULT '{}',
  poll_interval    INTEGER NOT NULL DEFAULT 15,
  retention_days   INTEGER,
  is_active        INTEGER NOT NULL DEFAULT 1,
  last_polled_at   TEXT,
  last_run_status  TEXT,
  last_run_error   TEXT,
  created_at       TEXT NOT NULL DEFAULT (datetime('now'))
)
"""

_DDL_CONNECTOR_RUNS = """
CREATE TABLE IF NOT EXISTS connector_runs (
  id               TEXT PRIMARY KEY,
  connector_id     TEXT NOT NULL,
  job_id           TEXT NOT NULL,
  items_fetched    INTEGER NOT NULL DEFAULT 0,
  items_new        INTEGER NOT NULL DEFAULT 0,
  items_duplicate  INTEGER NOT NULL DEFAULT 0,
  error            TEXT,
  started_at       TEXT NOT NULL DEFAULT (datetime('now')),
  completed_at     TEXT
)
"""

_DDL_JOBS_CONNECTOR_ID = """
ALTER TABLE ingestion_jobs ADD COLUMN connector_id TEXT
"""


class ConnectorType(str, Enum):
    github_issues = "github_issues"
    http_log = "http_log"
    git_repo = "git_repo"


class ConnectorConfig(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    project_id: str
    connector_type: ConnectorType
    config_json: str
    poll_interval: int
    retention_days: int | None = 60
    is_active: bool = True
    last_polled_at: str | None = None
    last_run_status: str | None = None
    last_run_error: str | None = None
    created_at: str


class ConnectorRun(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    connector_id: str
    job_id: str
    items_fetched: int = 0
    items_new: int = 0
    items_duplicate: int = 0
    error: str | None = None
    started_at: str
    completed_at: str | None = None


async def init_connectors_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(_DDL_CONNECTOR_CONFIGS)
        await db.execute(_DDL_CONNECTOR_RUNS)
        try:
            await db.execute(_DDL_JOBS_CONNECTOR_ID)
        except Exception:
            pass  # column already exists
        await db.commit()


async def create_connector(
    project_id: str,
    connector_type: ConnectorType,
    config_json: str,
    poll_interval: int,
    retention_days: int | None,
) -> ConnectorConfig:
    conn_id = str(uuid.uuid4())
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "INSERT INTO connector_configs "
            "(id, project_id, connector_type, config_json, poll_interval, retention_days) "
            "VALUES (?,?,?,?,?,?)",
            (conn_id, project_id, connector_type.value, config_json, poll_interval, retention_days),
        )
        await db.commit()
    return await get_connector(conn_id)


async def get_connector(connector_id: str) -> ConnectorConfig | None:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM connector_configs WHERE id = ?", (connector_id,)
        ) as cur:
            row = await cur.fetchone()
    return _row_to_config(row) if row else None


async def list_connectors(project_id: str) -> list[ConnectorConfig]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM connector_configs WHERE project_id = ? ORDER BY created_at",
            (project_id,),
        ) as cur:
            rows = await cur.fetchall()
    return [_row_to_config(r) for r in rows]


async def update_connector(
    connector_id: str,
    poll_interval: int | None = None,
    retention_days: int | None = None,
    is_active: bool | None = None,
    config_json: str | None = None,
) -> ConnectorConfig | None:
    fields, params = [], []
    if poll_interval is not None:
        fields.append("poll_interval = ?")
        params.append(poll_interval)
    if retention_days is not None:
        fields.append("retention_days = ?")
        params.append(retention_days)
    if is_active is not None:
        fields.append("is_active = ?")
        params.append(1 if is_active else 0)
    if config_json is not None:
        fields.append("config_json = ?")
        params.append(config_json)
    if not fields:
        return await get_connector(connector_id)
    params.append(connector_id)
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            f"UPDATE connector_configs SET {', '.join(fields)} WHERE id = ?", params
        )
        await db.commit()
    return await get_connector(connector_id)


async def delete_connector(connector_id: str) -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute("DELETE FROM connector_configs WHERE id = ?", (connector_id,))
        await db.commit()


async def mark_polled(
    connector_id: str, status: str, error: str | None = None
) -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "UPDATE connector_configs SET last_polled_at=datetime('now'), "
            "last_run_status=?, last_run_error=? WHERE id=?",
            (status, error, connector_id),
        )
        await db.commit()


async def get_due_connectors() -> list[ConnectorConfig]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM connector_configs WHERE is_active=1 AND ("
            "last_polled_at IS NULL OR "
            "datetime(last_polled_at, '+' || poll_interval || ' minutes') <= datetime('now')"
            ")"
        ) as cur:
            rows = await cur.fetchall()
    return [_row_to_config(r) for r in rows]


async def create_run(
    connector_id: str, job_id: str
) -> ConnectorRun:
    run_id = str(uuid.uuid4())
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "INSERT INTO connector_runs (id, connector_id, job_id) VALUES (?,?,?)",
            (run_id, connector_id, job_id),
        )
        await db.commit()
    return await get_run(run_id)


async def get_run(run_id: str) -> ConnectorRun | None:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM connector_runs WHERE id = ?", (run_id,)
        ) as cur:
            row = await cur.fetchone()
    return ConnectorRun(**dict(row)) if row else None


async def finish_run(
    run_id: str,
    items_fetched: int,
    items_new: int,
    items_duplicate: int,
    error: str | None = None,
) -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "UPDATE connector_runs SET items_fetched=?, items_new=?, items_duplicate=?, "
            "error=?, completed_at=datetime('now') WHERE id=?",
            (items_fetched, items_new, items_duplicate, error, run_id),
        )
        await db.commit()


def _row_to_config(row: aiosqlite.Row) -> ConnectorConfig:
    d = dict(row)
    d["is_active"] = bool(d["is_active"])
    return ConnectorConfig(**d)
