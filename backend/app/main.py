import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.config import settings
from app.api.retrieve import router as retrieve_router
from app.api.projects import router as projects_router
from app.api.ingest import router as ingest_router
from app.store.project_store import init_db

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    logger.info("startup chroma_path=%s", settings.chroma_path)
    yield
    logger.info("shutdown")


app = FastAPI(title="dev-desk", version="0.2.0", lifespan=lifespan)
app.include_router(retrieve_router)
app.include_router(projects_router)
app.include_router(ingest_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
