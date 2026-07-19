from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.retrieve.retriever import retrieve
from app.store.project_store import get_project
from app.store.vector_store import code_symbols

router = APIRouter(prefix="/symbols")
_MATCHES = ("exact", "exact", "prefix", "contains")
# below this a "similar" hit is mostly noise
MIN_SIMILAR = 0.25


class SymbolHit(BaseModel):
    symbol: str
    kind: str
    path: str
    start_line: int
    end_line: int
    language: str | None = None
    connector_id: str | None = None
    match: str


def rank(symbol: str, q: str) -> int | None:
    # "process" also matches "Worker.process"
    names = {symbol, symbol.rsplit(".", 1)[-1]}
    if q in names:
        return 0
    low = q.lower()
    lows = {n.lower() for n in names}
    if low in lows:
        return 1
    if any(n.startswith(low) for n in lows):
        return 2
    if low in symbol.lower():
        return 3
    return None


def _hit(m: dict, match: str) -> SymbolHit:
    return SymbolHit(symbol=m["symbol"], kind=m.get("kind", ""), path=m.get("path", m.get("source", "")),
                     start_line=int(m["start_line"]), end_line=int(m["end_line"]), language=m.get("language"),
                     connector_id=m.get("connector_id"), match=match)


@router.get("/{project_id}", response_model=list[SymbolHit])
async def find_symbols(project_id: str, q: str = Query(min_length=1, max_length=200),
                       limit: int = Query(20, ge=1, le=100)) -> list[SymbolHit]:
    project = await get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="project not found")
    q = q.strip()
    scored = []
    for m in code_symbols(project.collection_name):
        r = rank(m["symbol"], q)
        if r is not None:
            scored.append((r, len(m["symbol"]), m["symbol"], m))
    scored.sort(key=lambda x: x[:3])
    hits, seen = [], set()
    for r, _, _, m in scored:
        key = (m.get("path"), m["symbol"], m.get("start_line"))
        if key not in seen:
            seen.add(key)
            hits.append(_hit(m, _MATCHES[r]))
    # names did not match enough, try what the code is about
    if len(hits) < limit:
        for c in retrieve(q, project.collection_name, top_k=min(20, limit), source_type="code"):
            m = {**c.metadata, "source": c.source}
            key = (m.get("path"), m.get("symbol"), m.get("start_line"))
            if m.get("symbol") and key not in seen and (c.score or 0) >= MIN_SIMILAR:
                seen.add(key)
                hits.append(_hit(m, "similar"))
    return hits[:limit]
