import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, field_validator

from app.api.retrieve import ChunkResponse
from app.llm.whole_doc import ask_document
from app.store.project_store import get_project
from app.store.vector_store import source_chunks

router = APIRouter(prefix="/documents")


class AskRequest(BaseModel):
    source: str
    question: str

    @field_validator("question")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip() or len(v) > 2000:
            raise ValueError("question must be 1-2000 characters")
        return v


async def _chunks(project_id: str, source: str):
    project = await get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="project not found")
    chunks = source_chunks(project.collection_name, source)
    if not chunks:
        raise HTTPException(status_code=404, detail="document not found")
    return chunks


@router.get("/{project_id}", response_model=list[ChunkResponse])
async def document_parts(project_id: str, source: str):
    return await _chunks(project_id, source)


@router.post("/{project_id}/ask")
async def ask_whole_document(project_id: str, req: AskRequest) -> StreamingResponse:
    chunks = await _chunks(project_id, req.source)

    async def events():
        try:
            async for event in ask_document(req.question, req.source, chunks):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'error': f'answer failed: {exc}'})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
