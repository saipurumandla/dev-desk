from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, field_validator
from app.retrieve.retriever import retrieve
from app.models.chunk import Chunk
from app.models.source import VALID_SOURCE_TYPES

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
    try:
        return retrieve(req.query, req.collection, req.top_k, source_type=req.source_type)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
