from collections import defaultdict
from dataclasses import asdict

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.incidents.buckets import get_rules, series, set_rule
from app.incidents.spikes import Spike, SpikeRule, detect, fill
from app.store.project_store import get_project

router = APIRouter(prefix="/incidents")
LEVELS = ("critical", "error", "warning")


class RuleIn(BaseModel):
    window: int = Field(12, ge=3, le=288)
    z: float = Field(3.0, ge=1.0, le=20.0)
    min_count: int = Field(5, ge=1, le=100000)


async def _project(project_id: str):
    if await get_project(project_id) is None:
        raise HTTPException(status_code=404, detail="project not found")


async def find_spikes(project_id: str, start: str, end: str) -> list[Spike]:
    rules = await get_rules(project_id)
    rows: dict[tuple[str, str], list[tuple[str, int]]] = defaultdict(list)
    for r in await series(project_id, start, end):
        if r["level"] in LEVELS:
            rows[(r["service"], r["level"])].append((r["bucket"], r["count"]))
    spikes = []
    for (service, level), got in rows.items():
        rule = SpikeRule(**rules[service]) if service in rules else SpikeRule()
        spikes += detect(service, level, fill(got, start, end), rule)
    return sorted(spikes, key=lambda s: s.start)


@router.get("/{project_id}/spikes")
async def spikes(project_id: str, start: str = Query(...), end: str = Query(...)) -> list[dict]:
    await _project(project_id)
    return [asdict(s) for s in await find_spikes(project_id, start, end)]


@router.get("/{project_id}/rules")
async def rules(project_id: str) -> dict[str, dict]:
    await _project(project_id)
    return await get_rules(project_id)


@router.put("/{project_id}/rules/{service}", status_code=204)
async def put_rule(project_id: str, service: str, rule: RuleIn) -> None:
    await _project(project_id)
    await set_rule(project_id, service, rule.window, rule.z, rule.min_count)
