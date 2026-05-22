from fastapi import APIRouter, HTTPException, Query

from app.history.store import QueryHistoryEntry, list_history
from app.store.project_store import get_project

router = APIRouter(prefix="/history")


@router.get("/{project_id}", response_model=list[QueryHistoryEntry])
async def get_history(project_id: str, limit: int = Query(50, ge=1, le=200)) -> list[QueryHistoryEntry]:
    if await get_project(project_id) is None:
        raise HTTPException(status_code=404, detail="project not found")
    return await list_history(project_id, limit)
