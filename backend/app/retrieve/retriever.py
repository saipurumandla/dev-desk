import hashlib
import logging
from app.ingest.chunker import Chunk
from app.embed.embedder import embed_texts
from app.store.vector_store import query_collection

logger = logging.getLogger(__name__)


def retrieve(query: str, collection_name: str, top_k: int = 5) -> list[Chunk]:
    if not query or not query.strip() or len(query) > 1000:
        raise ValueError("query must be 1–1000 characters")
    if top_k < 1 or top_k > 20:
        raise ValueError("top_k must be 1–20")

    embeddings = embed_texts([query])
    raw = query_collection(collection_name, embeddings[0], top_k)

    chunks: list[Chunk] = []
    for item in raw:
        score = 1.0 - item["distance"]
        chunk_id = hashlib.sha256(
            f"{item['source']}{item['chunk_idx']}".encode()
        ).hexdigest()
        chunks.append(
            Chunk(
                id=chunk_id,
                text=item["text"],
                source=item["source"],
                chunk_idx=item["chunk_idx"],
                score=score,
            )
        )
    logger.debug("retrieved %d chunks for query len=%d", len(chunks), len(query))
    return chunks
