import asyncio
import structlog
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.config import settings
from app.logging_config import configure_logging

configure_logging(
    log_level=settings.log_level,
    log_file=settings.log_file or None,
    max_bytes=settings.log_max_bytes,
    backup_count=settings.log_backup_count,
)
from app.api.retrieve import router as retrieve_router
from app.api.projects import router as projects_router
from app.api.ingest import router as ingest_router
from app.store.project_store import init_db
from app.jobs.store import init_jobs_db
from app.jobs.worker import run_worker
from app.ingest.hash_tracker import init_hash_db
from app.history.store import init_history_db
from app.analytics.routes import router as analytics_router
from app.history.routes import router as history_router
from app.api.code import router as code_router
from app.api.related import router as related_router
from app.api.symbols import router as symbols_router
from app.api.documents import router as documents_router
from app.api.health import router as health_router
from app.api.connectors import router as connectors_router
from app.api.archive import router as archive_router
from app.connectors.models import init_connectors_db
from app.connectors.commit_links import init_commit_links_db
from app.incidents.buckets import init_buckets_db, init_rules_db
from app.incidents.reports import init_reports_db
from app.api.incidents import router as incidents_router
from app.connectors.scheduler import connector_scheduler_loop
from app.archive.store import init_archive_db
from app.archive.sweeper import archive_sweeper_loop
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
    await init_connectors_db()
    await init_commit_links_db()
    await init_buckets_db()
    await init_rules_db()
    await init_reports_db()
    await init_archive_db()
    if settings.llm_provider == "ollama":
        try:
            verify_ollama_model()
        except RuntimeError as exc:
            # search and upload work without llm, only answers need it
            log.warning("llm not ready", error=str(exc))
    worker_task = asyncio.create_task(run_worker())
    scheduler_task = asyncio.create_task(connector_scheduler_loop())
    sweeper_task = asyncio.create_task(archive_sweeper_loop())
    log.info("startup", chroma_path=str(settings.chroma_path), llm_provider=settings.llm_provider)
    yield
    worker_task.cancel()
    scheduler_task.cancel()
    sweeper_task.cancel()
    await asyncio.gather(worker_task, scheduler_task, sweeper_task, return_exceptions=True)
    log.info("shutdown")


app = FastAPI(title="dev-desk", version="1.0.0", lifespan=lifespan)
app.include_router(retrieve_router)
app.include_router(projects_router)
app.include_router(ingest_router)
app.include_router(analytics_router)
app.include_router(history_router)
app.include_router(code_router)
app.include_router(related_router)
app.include_router(symbols_router)
app.include_router(documents_router)
app.include_router(incidents_router)
app.include_router(health_router)
app.include_router(connectors_router)
app.include_router(archive_router)

app.add_middleware(APIKeyMiddleware, api_key=settings.api_key)
app.add_middleware(RateLimitMiddleware, requests=settings.rate_limit_requests, window_seconds=settings.rate_limit_window)
app.add_middleware(RequestIDMiddleware)
