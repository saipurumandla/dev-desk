import hashlib
import logging
from app.models.chunk import Chunk
from app.models.source import VALID_SOURCE_TYPES
from app.embed.embedder import embed_query
from app.store.vector_store import query_collection

logger = logging.getLogger(__name__)
# chroma metadata a caller can use; the rest is bookkeeping
CODE_FIELDS = ("path", "symbol", "kind", "start_line", "end_line", "commit", "language", "repo", "connector_id",
               "section", "page_end")


def retrieve(
    query: str,
    collection_name: str,
    top_k: int = 5,
    source_type: str | None = None,
) -> list[Chunk]:
    if not query or not query.strip() or len(query) > 1000:
        raise ValueError("query must be 1–1000 characters")
    if top_k < 1 or top_k > 20:
        raise ValueError("top_k must be 1–20")
    if source_type is not None and source_type not in VALID_SOURCE_TYPES:
        raise ValueError(f"invalid source_type: {source_type}")

    raw = query_collection(collection_name, embed_query(query), top_k, source_type=source_type)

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
                source_type=item.get("source_type", "document"),
                metadata={k: str(v) for k, v in item.get("metadata", {}).items() if k in CODE_FIELDS},
                page=int(item["metadata"]["page"]) if "page" in item.get("metadata", {}) else None,
            )
        )
    logger.debug("retrieved %d chunks query_len=%d source_type=%s", len(chunks), len(query), source_type)
    return chunks
