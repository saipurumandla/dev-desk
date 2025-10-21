import aiosqlite
import structlog
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict
from app.config import settings
from app.store.project_store import get_project

log = structlog.get_logger(__name__)
router = APIRouter(prefix="/analytics")


class SourceVolume(BaseModel):
    source: str
    count: int


class DailyVolume(BaseModel):
    date: str
    count: int


class AnalyticsSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    project_id: str
    total_queries: int
    avg_latency_ms: float
    avg_faithfulness: float | None
    top_sources: list[SourceVolume]
    daily_volume: list[DailyVolume]


@router.get("/{project_id}", response_model=AnalyticsSummary)
async def get_analytics(project_id: str) -> AnalyticsSummary:
    project = await get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="project not found")

    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row

        async with db.execute(
            "SELECT COUNT(*) as total, AVG(latency_ms) as avg_lat, AVG(faithfulness_score) as avg_faith "
            "FROM query_history WHERE project_id = ?",
            (project_id,),
        ) as cur:
            summary_row = dict(await cur.fetchone())

        async with db.execute(
            "SELECT source_ids FROM query_history WHERE project_id = ?",
            (project_id,),
        ) as cur:
            rows = await cur.fetchall()

        async with db.execute(
            "SELECT date(created_at) as date, COUNT(*) as count FROM query_history "
            "WHERE project_id = ? GROUP BY date(created_at) ORDER BY date DESC LIMIT 30",
            (project_id,),
        ) as cur:
            daily_rows = await cur.fetchall()

    import json
    from collections import Counter
    source_counter: Counter = Counter()
    for row in rows:
        ids = json.loads(row["source_ids"])
        source_counter.update(ids)
    top_sources = [
        SourceVolume(source=src, count=cnt)
        for src, cnt in source_counter.most_common(10)
    ]

    log.info("analytics fetched", project_id=project_id, total=summary_row["total"])
    return AnalyticsSummary(
        project_id=project_id,
        total_queries=summary_row["total"] or 0,
        avg_latency_ms=round(summary_row["avg_lat"] or 0.0, 1),
        avg_faithfulness=round(summary_row["avg_faith"], 4) if summary_row["avg_faith"] is not None else None,
        top_sources=top_sources,
        daily_volume=[DailyVolume(date=r["date"], count=r["count"]) for r in daily_rows],
    )
