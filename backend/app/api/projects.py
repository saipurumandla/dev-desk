from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict
from app.store.project_store import create_project, get_project, list_projects
from app.models.project import Project

router = APIRouter(prefix="/projects")


class CreateProjectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    description: str = ""


@router.post("", response_model=Project, status_code=201)
async def create(req: CreateProjectRequest) -> Project:
    return await create_project(req.name, req.description)


@router.get("", response_model=list[Project])
async def list_all() -> list[Project]:
    return await list_projects()


@router.get("/{project_id}", response_model=Project)
async def get_one(project_id: str) -> Project:
    project = await get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="project not found")
    return project
