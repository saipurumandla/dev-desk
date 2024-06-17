import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.config import settings
from app.api.retrieve import router as retrieve_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "startup chroma_path=%s embed_model=%s",
        settings.chroma_path,
        settings.embed_model,
    )
    yield
    logger.info("shutdown")


app = FastAPI(title="dev-desk", version="0.1.0", lifespan=lifespan)
app.include_router(retrieve_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
