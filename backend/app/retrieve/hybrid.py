from app.models.chunk import Chunk
from app.embed.embedder import embed_texts
from app.store.vector_store import query_collection
from app.retrieve.bm25_index import bm25_search
import hashlib
import logging

logger = logging.getLogger(__name__)

_RRF_K = 60


def reciprocal_rank_fusion(
    vector_results: list[Chunk],
    bm25_results: list[Chunk],
    k: int = _RRF_K,
) -> list[Chunk]:
    scores: dict[str, float] = {}
    chunk_map: dict[str, Chunk] = {}

    for rank, chunk in enumerate(vector_results):
        scores[chunk.id] = scores.get(chunk.id, 0.0) + 1.0 / (rank + k)
        chunk_map[chunk.id] = chunk

    for rank, chunk in enumerate(bm25_results):
        scores[chunk.id] = scores.get(chunk.id, 0.0) + 1.0 / (rank + k)
        if chunk.id not in chunk_map:
            chunk_map[chunk.id] = chunk

    ranked_ids = sorted(scores, key=lambda cid: scores[cid], reverse=True)
    result = []
    for cid in ranked_ids:
        base = chunk_map[cid]
        vec = next((c for c in vector_results if c.id == cid), None)
        bm = next((c for c in bm25_results if c.id == cid), None)
        result.append(
            Chunk(
                id=base.id,
                text=base.text,
                source=base.source,
                chunk_idx=base.chunk_idx,
                score=scores[cid],
                page=base.page,
                source_type=base.source_type,
                metadata=base.metadata,
                vector_score=vec.score if vec else None,
                bm25_score=bm.bm25_score if bm else None,
            )
        )
    return result


def hybrid_retrieve(
    query: str,
    collection_name: str,
    top_k: int = 5,
    source_type: str | None = None,
) -> list[Chunk]:
    embeddings = embed_texts([query])
    raw = query_collection(collection_name, embeddings[0], top_k * 4, source_type=source_type)

    vector_chunks: list[Chunk] = []
    for item in raw:
        cid = hashlib.sha256(f"{item['source']}{item['chunk_idx']}".encode()).hexdigest()
        vector_chunks.append(
            Chunk(
                id=cid,
                text=item["text"],
                source=item["source"],
                chunk_idx=item["chunk_idx"],
                score=1.0 - item["distance"],
                source_type=item.get("source_type", "document"),
                vector_score=1.0 - item["distance"],
            )
        )

    bm25_chunks = bm25_search(query, vector_chunks, top_k=top_k * 4)
    fused = reciprocal_rank_fusion(vector_chunks, bm25_chunks)
    logger.debug("hybrid retrieved %d fused from %d vector chunks", len(fused), len(vector_chunks))
    return fused[:top_k]
