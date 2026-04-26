import aiosqlite
import structlog
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from app.config import settings

log = structlog.get_logger(__name__)
router = APIRouter()


async def _check_sqlite() -> str | None:
    try:
        async with aiosqlite.connect(settings.db_path) as db:
            await db.execute("SELECT 1")
        return None
    except Exception as exc:
        return str(exc)


def _check_chromadb() -> str | None:
    try:
        from app.store.vector_store import get_client
        get_client().heartbeat()
        return None
    except Exception as exc:
        return str(exc)


def _check_llm() -> str | None:
    try:
        from app.llm.generator import get_client, verify_ollama_model
        if settings.llm_provider == "ollama":
            verify_ollama_model()
        else:
            get_client()
        return None
    except Exception as exc:
        return str(exc)


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
async def readiness() -> JSONResponse:
    checks = {
        "sqlite": await _check_sqlite(),
        "chromadb": _check_chromadb(),
        "llm": _check_llm(),
    }
    failures = {k: v for k, v in checks.items() if v is not None}
    status = "ok" if not failures else "degraded"
    code = 200 if not failures else 503
    if failures:
        log.warning("readiness check failed", failures=failures)
    return JSONResponse({"status": status, "checks": {k: "ok" if v is None else v for k, v in checks.items()}}, status_code=code)
