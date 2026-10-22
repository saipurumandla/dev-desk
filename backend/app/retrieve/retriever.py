import hashlib
import logging
from app.models.chunk import Chunk
from app.models.source import VALID_SOURCE_TYPES
from app.embed.embedder import embed_query
from app.config import settings
from app.retrieve.keyword import keyword_search
from app.store.vector_store import query_collection

logger = logging.getLogger(__name__)
# see eval/REPORT.md: this beat vector alone
POOL = 50
RRF_K = 60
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

    vector = query_collection(collection_name, embed_query(query), POOL, source_type=source_type)
    keyword = keyword_search(collection_name, query, POOL, source_type)
    fused: dict[tuple[str, int], float] = {}
    items: dict[tuple[str, int], dict] = {}
    for ranking in (vector, keyword):
        for rank, item in enumerate(ranking):
            key = (item["source"], item["chunk_idx"])
            fused[key] = fused.get(key, 0.0) + 1 / (RRF_K + rank)
            items.setdefault(key, item)  # vector first, it has the distance

    chunks: list[Chunk] = []
    order = sorted(fused, key=fused.get, reverse=True)
    if settings.reranker and len(order) > 1:
        from app.retrieve.reranker import _get_encoder
        pool = order[:max(top_k, settings.rerank_pool)]
        scores = _get_encoder(settings.reranker).predict([(query, items[k]["text"]) for k in pool])
        order = [k for _, k in sorted(zip(scores, pool), key=lambda x: -x[0])]
    for key in order[:top_k]:
        item = items[key]
        meta = item.get("metadata", {})
        chunks.append(
            Chunk(
                id=hashlib.sha256(f"{item['source']}{item['chunk_idx']}".encode()).hexdigest(),
                text=item["text"],
                source=item["source"],
                chunk_idx=item["chunk_idx"],
                # cosine for vector hits; keyword-only hits have none
                score=1.0 - item["distance"] if "distance" in item else 0.0,
                source_type=item.get("source_type", "document"),
                metadata={k: str(v) for k, v in meta.items() if k in CODE_FIELDS},
                page=int(meta["page"]) if "page" in meta else None,
            )
        )
    logger.debug("retrieved %d chunks query_len=%d source_type=%s", len(chunks), len(query), source_type)
    return chunks
