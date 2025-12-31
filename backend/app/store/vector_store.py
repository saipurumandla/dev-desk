import logging
import chromadb
from app.config import settings
from app.models.chunk import Chunk

logger = logging.getLogger(__name__)

_client: chromadb.ClientAPI | None = None


def get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        settings.chroma_path.mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(path=str(settings.chroma_path))
        logger.info("chroma client initialised at %s", settings.chroma_path)
    return _client


_COLLECTION_METADATA = {"hnsw:space": "cosine"}


def upsert_chunks(
    collection_name: str,
    chunks: list[Chunk],
    embeddings: list[list[float]],
) -> None:
    col = get_client().get_or_create_collection(collection_name, metadata=_COLLECTION_METADATA)
    col.upsert(
        ids=[c.id for c in chunks],
        documents=[c.text for c in chunks],
        embeddings=embeddings,
        metadatas=[
            {"source": c.source, "chunk_idx": c.chunk_idx, "source_type": c.source_type}
            for c in chunks
        ],
    )
    logger.debug("upserted %d chunks into collection %s", len(chunks), collection_name)


def query_collection(
    collection_name: str,
    query_embedding: list[float],
    top_k: int,
    source_type: str | None = None,
) -> list[dict]:
    col = get_client().get_or_create_collection(collection_name, metadata=_COLLECTION_METADATA)
    where = {"source_type": {"$eq": source_type}} if source_type else None
    results = col.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
        where=where,
    )
    return _parse_results(results)


def _parse_results(results: dict) -> list[dict]:
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]
    return [
        {
            "text": docs[i],
            "source": metas[i].get("source", ""),
            "chunk_idx": int(metas[i].get("chunk_idx", 0)),
            "source_type": metas[i].get("source_type", "document"),
            "distance": distances[i],
        }
        for i in range(len(docs))
    ]
