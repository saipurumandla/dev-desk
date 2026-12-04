import json
from collections import defaultdict
from dataclasses import asdict

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.connectors.commit_links import events_between
from app.incidents.buckets import get_rules, parse_time, series, set_rule
from app.incidents.draft import draft_summary
from app.incidents.reports import Report, ReportIn, get_report, list_reports, save_report
from app.incidents.spikes import Spike, SpikeRule, detect, fill
from app.store.project_store import get_project
from app.store.vector_store import log_chunks

router = APIRouter(prefix="/incidents")
LEVELS = ("critical", "error", "warning")


class RuleIn(BaseModel):
    window: int = Field(12, ge=3, le=288)
    z: float = Field(3.0, ge=1.0, le=20.0)
    min_count: int = Field(5, ge=1, le=100000)


def window(start: str, end: str) -> tuple[str, str]:
    # buckets are naive utc, so turn Z or +02:00 into that
    a, b = parse_time(start), parse_time(end)
    if a is None or b is None:
        raise HTTPException(status_code=422, detail="start and end must be ISO times like 2026-09-05T08:00")
    if b <= a:
        raise HTTPException(status_code=422, detail="end must be after start")
    return a.isoformat(timespec="minutes"), b.isoformat(timespec="minutes")


async def _project(project_id: str):
    project = await get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="project not found")
    return project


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
    return [asdict(s) for s in await find_spikes(project_id, *window(start, end))]


@router.get("/{project_id}/rules")
async def rules(project_id: str) -> dict[str, dict]:
    await _project(project_id)
    return await get_rules(project_id)


@router.put("/{project_id}/rules/{service}", status_code=204)
async def put_rule(project_id: str, service: str, rule: RuleIn) -> None:
    await _project(project_id)
    await set_rule(project_id, service, rule.window, rule.z, rule.min_count)


async def timeline_events(project_id: str, start: str, end: str) -> list[dict]:
    commits, issues = await events_between(project_id, start, end)
    events = [{"kind": "spike", "time": s.start, "end": s.end, "title": f"{s.level} spike in {s.service}",
               "detail": f"{s.peak} lines in 5 min, usual {s.baseline:g}", "service": s.service, "level": s.level,
               "z": s.peak_z} for s in await find_spikes(project_id, start, end)]
    events += [{"kind": "commit", "time": c["committed_at"][:16], "title": c["subject"], "detail": f"{c['author']} · {c['repo']}",
                "sha": c["sha"], "repo": c["repo"], "files": c["files"]} for c in commits]
    events += [{"kind": "issue", "time": i["created_at"][:16], "title": f"#{i['number']} {i['title']}",
                "detail": f"{i['state']} · {i['repo']}", "number": i["number"], "repo": i["repo"]} for i in issues]
    # same minute: commit, then spike, then reports
    order = {"commit": 0, "spike": 1, "issue": 2}
    return sorted(events, key=lambda e: (e["time"], order[e["kind"]]))


@router.get("/{project_id}/timeline")
async def timeline(project_id: str, start: str = Query(...), end: str = Query(...)) -> list[dict]:
    await _project(project_id)
    return await timeline_events(project_id, *window(start, end))


@router.get("/{project_id}/logs")
async def spike_logs(project_id: str, service: str, level: str, start: str, end: str,
                     limit: int = Query(50, ge=1, le=500)) -> list[dict]:
    project = await _project(project_id)
    start, end = window(start, end)
    rows = [r for r in log_chunks(project.collection_name, service, level) if start <= str(r.get("log_time", "")) < end]
    rows.sort(key=lambda r: r["log_time"])
    return [{"id": r["id"], "time": r["log_time"], "text": compact(r["text"]), "source": r.get("source", "")} for r in rows[:limit]]


def compact(text: str) -> str:
    # "level: ERROR / message: x" reads better as "ERROR x"
    fields = dict(line.split(": ", 1) for line in text.split("\n") if ": " in line)
    message = fields.get("message") or fields.get("msg")
    if not message:
        return text
    return f"{fields.get('level', '').upper()} {message}".strip()


class Window(BaseModel):
    start: str
    end: str


@router.post("/{project_id}/draft")
async def draft(project_id: str, w: Window) -> StreamingResponse:
    project = await _project(project_id)
    w.start, w.end = window(w.start, w.end)
    events = await timeline_events(project_id, w.start, w.end)
    if not events:
        raise HTTPException(status_code=422, detail="nothing in this window to summarise")
    logs = {}
    for i, e in enumerate(events, start=1):
        if e["kind"] == "spike":
            rows = [r for r in log_chunks(project.collection_name, e["service"], e["level"])
                    if e["time"] <= str(r.get("log_time", "")) < e["end"]]
            logs[i] = [compact(r["text"]) for r in sorted(rows, key=lambda r: r["log_time"])[:5]]

    async def stream():
        yield f"data: {json.dumps({'events': len(events)})}\n\n"
        try:
            async for token in draft_summary(w.start, w.end, events, logs):
                yield f"data: {json.dumps({'token': token})}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'error': f'draft failed: {exc}'})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@router.get("/{project_id}/reports", response_model=list[Report])
async def reports(project_id: str) -> list[Report]:
    await _project(project_id)
    return await list_reports(project_id)


@router.post("/{project_id}/reports", response_model=Report, status_code=201)
async def create_report(project_id: str, data: ReportIn) -> Report:
    await _project(project_id)
    return await save_report(project_id, data)


@router.put("/{project_id}/reports/{report_id}", response_model=Report)
async def update_report(project_id: str, report_id: str, data: ReportIn) -> Report:
    await _project(project_id)
    saved = await save_report(project_id, data, report_id)
    if saved is None:
        raise HTTPException(status_code=404, detail="report not found")
    return saved


@router.get("/{project_id}/reports/{report_id}", response_model=Report)
async def one_report(project_id: str, report_id: str) -> Report:
    await _project(project_id)
    found = await get_report(project_id, report_id)
    if found is None:
        raise HTTPException(status_code=404, detail="report not found")
    return found
