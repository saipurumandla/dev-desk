import asyncio
import structlog
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.config import settings
from app.api.retrieve import router as retrieve_router
from app.api.projects import router as projects_router
from app.api.ingest import router as ingest_router
from app.store.project_store import init_db
from app.jobs.store import init_jobs_db
from app.jobs.worker import run_worker
from app.ingest.hash_tracker import init_hash_db
from app.history.store import init_history_db
from app.analytics.routes import router as analytics_router
from app.llm.generator import verify_ollama_model
from app.middleware.auth import APIKeyMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.request_id import RequestIDMiddleware

log = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await init_jobs_db()
    await init_hash_db()
    await init_history_db()
    if settings.llm_provider == "ollama":
        verify_ollama_model()
    worker_task = asyncio.create_task(run_worker())
    log.info("startup", chroma_path=str(settings.chroma_path), llm_provider=settings.llm_provider)
    yield
    worker_task.cancel()
    log.info("shutdown")


app = FastAPI(title="dev-desk", version="1.0.0", lifespan=lifespan)
app.include_router(retrieve_router)
app.include_router(projects_router)
app.include_router(ingest_router)
app.include_router(analytics_router)

app.add_middleware(APIKeyMiddleware, api_key=settings.api_key)
app.add_middleware(RateLimitMiddleware, requests=settings.rate_limit_requests, window_seconds=settings.rate_limit_window)
app.add_middleware(RequestIDMiddleware)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
