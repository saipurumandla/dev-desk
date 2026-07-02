from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.config import settings
from app.connectors.models import ConnectorType, get_connector

router = APIRouter(prefix="/code")


class CodeLines(BaseModel):
    path: str
    first_line: int
    lines: list[str]
    start_line: int
    end_line: int


@router.get("/{project_id}/{connector_id}", response_model=CodeLines)
async def code_lines(
    project_id: str,
    connector_id: str,
    path: str,
    start: int = Query(ge=1),
    end: int = Query(ge=1),
    context: int = Query(8, ge=0, le=50),
) -> CodeLines:
    config = await get_connector(connector_id)
    if config is None or config.project_id != project_id or config.connector_type != ConnectorType.git_repo:
        raise HTTPException(status_code=404, detail="repository not found")
    root = (settings.repos_path / connector_id).resolve()
    file = (root / path).resolve()
    # path is from the client, keep it inside the clone
    if not file.is_relative_to(root) or ".git" in Path(path).parts or not file.is_file():
        raise HTTPException(status_code=404, detail="file not found")
    lines = file.read_text(encoding="utf-8", errors="replace").split("\n")
    first = max(1, start - context)
    last = min(len(lines), max(end, start) + context)
    return CodeLines(path=path, first_line=first, lines=lines[first - 1:last], start_line=start, end_line=end)
