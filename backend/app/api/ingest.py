import tempfile
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File
from app.store.project_store import get_project, increment_document_count
from app.ingest.loader import load_file
from app.ingest.cleaner import clean_text
from app.ingest.chunker import chunk_text
from app.embed.embedder import embed_texts
from app.store.vector_store import upsert_chunks
from app.config import settings

router = APIRouter(prefix="/projects")

_ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".log"}
_MAX_FILE_BYTES = 50 * 1024 * 1024


@router.post("/{project_id}/ingest", status_code=202)
async def ingest_file(project_id: str, file: UploadFile = File(...)) -> dict:
    project = await get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="project not found")

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in _ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=422, detail=f"unsupported file type: {suffix}")

    content = await file.read()
    if len(content) > _MAX_FILE_BYTES:
        raise HTTPException(status_code=413, detail="file exceeds 50 MB limit")

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        raw = load_file(tmp_path)
    finally:
        tmp_path.unlink(missing_ok=True)

    cleaned = clean_text(raw)
    chunks = chunk_text(cleaned, source=file.filename or "", chunk_size=settings.chunk_size, overlap=settings.chunk_overlap)
    embeddings = embed_texts([c.text for c in chunks])
    upsert_chunks(project.collection_name, chunks, embeddings)
    await increment_document_count(project_id)
    return {"chunks_indexed": len(chunks)}
