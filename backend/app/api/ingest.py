import tempfile
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, File
from app.store.project_store import get_project
from app.jobs.store import create_job, get_job, IngestionJob
from app.jobs.worker import enqueue
from app.config import settings

router = APIRouter(prefix="/projects")

_ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".log", ".json"}
_MAX_FILE_BYTES = 50 * 1024 * 1024


@router.post("/{project_id}/ingest", status_code=202)
async def ingest_file(
    project_id: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
) -> dict:
    project = await get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="project not found")

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in _ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=422, detail=f"unsupported file type: {suffix}")

    content = await file.read()
    if len(content) > _MAX_FILE_BYTES:
        raise HTTPException(status_code=413, detail="file exceeds 50 MB limit")

    tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    tmp.write(content)
    tmp.close()
    tmp_path = Path(tmp.name)

    original_name = Path(file.filename or tmp_path.name).name
    job = await create_job(project_id, total_files=1)
    background_tasks.add_task(enqueue, job.id, project_id, tmp_path, original_name)
    return {"job_id": job.id}


@router.get("/jobs/{job_id}", response_model=IngestionJob)
async def get_job_status(job_id: str) -> IngestionJob:
    job = await get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    return job
