import json
import time
from fastapi import APIRouter, HTTPException
from starlette.concurrency import iterate_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, field_validator, model_validator
from app.retrieve.retriever import retrieve
from app.retrieve.cache import cache_key, get_cached, set_cached
from app.models.chunk import Chunk
from app.models.source import VALID_SOURCE_TYPES
from app.store.project_store import get_project
from app.history.recorder import record_answer

router = APIRouter()


class RetrieveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str
    collection: str = "default"
    top_k: int = 5
    source_type: str | None = None

    @field_validator("query")
    @classmethod
    def query_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("query must not be empty")
        if len(v) > 1000:
            raise ValueError("query exceeds 1000 characters")
        return v

    @field_validator("top_k")
    @classmethod
    def top_k_range(cls, v: int) -> int:
        if v < 1 or v > 20:
            raise ValueError("top_k must be 1–20")
        return v

    @field_validator("source_type")
    @classmethod
    def source_type_valid(cls, v: str | None) -> str | None:
        if v is not None and v not in VALID_SOURCE_TYPES:
            raise ValueError(f"source_type must be one of {VALID_SOURCE_TYPES}")
        return v


class ChunkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    text: str
    source: str
    chunk_idx: int
    score: float
    source_type: str = "document"
    # code only
    path: str | None = None
    symbol: str | None = None
    kind: str | None = None
    start_line: int | None = None
    end_line: int | None = None
    commit: str | None = None
    language: str | None = None
    connector_id: str | None = None
    # documents
    page: int | None = None
    page_end: int | None = None
    section: str | None = None

    @model_validator(mode="before")
    @classmethod
    def code_fields(cls, v):
        if isinstance(v, Chunk):
            meta = v.metadata or {}
            return {"id": v.id, "text": v.text, "source": v.source, "chunk_idx": v.chunk_idx,
                    "score": v.score or 0.0, "source_type": v.source_type, "page": v.page, **meta}
        return v


@router.post("/retrieve", response_model=list[ChunkResponse])
async def retrieve_chunks(req: RetrieveRequest) -> list[Chunk]:
    project = await get_project(req.collection)
    collection_name = project.collection_name if project else req.collection
    key = cache_key(req.query, collection_name, req.top_k, req.source_type)
    cached = get_cached(key)
    if cached is not None:
        return cached
    try:
        results = retrieve(req.query, collection_name, req.top_k, source_type=req.source_type)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    set_cached(key, results)
    return results


@router.post("/retrieve/stream")
async def retrieve_stream(req: RetrieveRequest) -> StreamingResponse:
    from app.llm.generator import stream_answer, verify_ollama_model
    from app.config import settings

    started = time.monotonic()
    project = await get_project(req.collection)
    collection_name = project.collection_name if project else req.collection

    try:
        chunks = retrieve(req.query, collection_name, req.top_k, source_type=req.source_type)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if settings.llm_provider == "ollama":
        try:
            verify_ollama_model()
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    async def event_stream():
        parts: list[str] = []
        try:
            # the llm client blocks, keep it off the event loop
            async for token in iterate_in_threadpool(stream_answer(req.query, chunks)):
                parts.append(token)
                yield f"data: {json.dumps({'token': token})}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'error': f'answer failed: {exc}'})}\n\n"
            parts = []
        if project and parts:
            await record_answer(project.id, req.query, "".join(parts), chunks, started)
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
