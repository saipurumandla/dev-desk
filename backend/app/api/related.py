from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.connectors.commit_links import links_for_issue
from app.store.project_store import get_project
from app.store.vector_store import source_metadata

router = APIRouter(prefix="/related")


class Symbol(BaseModel):
    symbol: str
    kind: str
    start_line: int
    end_line: int


class TouchedFile(BaseModel):
    path: str
    language: str | None = None
    connector_id: str
    symbols: list[Symbol]


class LinkedCommit(BaseModel):
    sha: str
    kind: str
    subject: str
    author: str
    committed_at: str
    repo: str
    files: list[TouchedFile]


@router.get("/{project_id}/issues/{number}", response_model=list[LinkedCommit])
async def issue_changes(project_id: str, number: int) -> list[LinkedCommit]:
    project = await get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="project not found")
    links = await links_for_issue(project_id, number)
    wanted = sorted({f"{link['repo']}/{f}" for link in links for f in link["files"]})
    by_source: dict[str, list[dict]] = {}
    for meta in source_metadata(project.collection_name, wanted):
        by_source.setdefault(meta["source"], []).append(meta)
    out = []
    for link in links:
        files = []
        for path in link["files"]:
            metas = by_source.get(f"{link['repo']}/{path}", [])
            # files that are gone or not text are left out
            if not metas:
                continue
            symbols = sorted(
                (Symbol(symbol=m["symbol"], kind=m.get("kind", ""), start_line=int(m["start_line"]), end_line=int(m["end_line"]))
                 for m in metas if m.get("symbol")),
                key=lambda s: s.start_line,
            )
            files.append(TouchedFile(path=path, language=metas[0].get("language"), connector_id=link["connector_id"], symbols=symbols))
        out.append(LinkedCommit(**{k: link[k] for k in ("sha", "kind", "subject", "author", "committed_at", "repo")}, files=files))
    return out
