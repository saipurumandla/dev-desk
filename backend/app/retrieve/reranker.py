import logging
from sentence_transformers import CrossEncoder
from app.models.chunk import Chunk

logger = logging.getLogger(__name__)

_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
_encoder: CrossEncoder | None = None


def _get_encoder() -> CrossEncoder:
    global _encoder
    if _encoder is None:
        _encoder = CrossEncoder(_MODEL)
    return _encoder


def rerank(query: str, chunks: list[Chunk], top_k: int = 5) -> list[Chunk]:
    if not chunks:
        return []
    encoder = _get_encoder()
    pairs = [(query, c.text) for c in chunks]
    scores = encoder.predict(pairs)
    ranked = sorted(zip(scores, chunks), key=lambda x: x[0], reverse=True)
    logger.debug("reranker scored %d chunks, returning top %d", len(chunks), top_k)
    return [
        Chunk(
            id=c.id,
            text=c.text,
            source=c.source,
            chunk_idx=c.chunk_idx,
            score=float(s),
            page=c.page,
            source_type=c.source_type,
            metadata=c.metadata,
            vector_score=c.vector_score,
            bm25_score=c.bm25_score,
            rerank_score=float(s),
        )
        for s, c in ranked[:top_k]
    ]
