import re
from rank_bm25 import BM25Okapi
from app.models.chunk import Chunk


type TokenList = list[str]


def tokenize(text: str) -> TokenList:
    return re.findall(r"\b\w+\b", text.lower())


def build_index(chunks: list[Chunk]) -> BM25Okapi:
    return BM25Okapi([tokenize(c.text) for c in chunks])


def bm25_search(query: str, chunks: list[Chunk], top_k: int) -> list[Chunk]:
    if not chunks:
        return []
    index = build_index(chunks)
    scores = index.get_scores(tokenize(query))
    ranked = sorted(zip(scores, chunks), key=lambda x: x[0], reverse=True)
    return [
        Chunk(
            id=c.id,
            text=c.text,
            source=c.source,
            chunk_idx=c.chunk_idx,
            score=float(score),
            page=c.page,
            source_type=c.source_type,
            metadata=c.metadata,
            bm25_score=float(score),
        )
        for score, c in ranked[:top_k]
    ]
