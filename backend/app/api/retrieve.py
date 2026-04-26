import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, field_validator
from app.retrieve.retriever import retrieve
from app.retrieve.cache import cache_key, get_cached, set_cached
from app.models.chunk import Chunk
from app.models.source import VALID_SOURCE_TYPES
from app.store.project_store import get_project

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

    def event_stream():
        try:
            for token in stream_answer(req.query, chunks):
                yield f"data: {json.dumps({'token': token})}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'error': f'answer failed: {exc}'})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
