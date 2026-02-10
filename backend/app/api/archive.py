import json
from dataclasses import replace
from fastapi import APIRouter, HTTPException
from app.archive.store import (
    ArchivedChunk,
    get_archived_chunk,
    list_archive_stats,
)
from app.store.project_store import get_project
from app.ingest.cleaner import clean_text
from app.ingest.chunker import chunk_text
from app.embed.embedder import embed_texts
from app.store.vector_store import upsert_chunks

router = APIRouter(prefix="/archive")


@router.get("/{project_id}")
async def get_archive_stats(project_id: str) -> list[dict]:
    project = await get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="project not found")
    return await list_archive_stats(project_id)


@router.post("/{project_id}/{chunk_id}/restore")
async def restore_chunk(project_id: str, chunk_id: str) -> dict:
    project = await get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="project not found")

    archived = await get_archived_chunk(chunk_id)
    if archived is None:
        raise HTTPException(status_code=404, detail="archived chunk not found")

    cleaned = clean_text(archived.text)
    chunks = chunk_text(cleaned, source=archived.source)
    if not chunks:
        return {"restored": True, "chunks": 0}

    meta = json.loads(archived.metadata)
    meta["connector_id"] = archived.connector_id
    meta["indexed_at"] = archived.indexed_at
    chunks = [replace(c, metadata={**c.metadata, **{k: str(v) for k, v in meta.items()}}) for c in chunks]
    embeddings = embed_texts([c.text for c in chunks])
    upsert_chunks(project.collection_name, chunks, embeddings)

    return {"restored": True, "chunks": len(chunks)}
