from rank_bm25 import BM25Okapi

from app.retrieve.bm25_index import tokenize
from app.store.vector_store import all_chunks, version

# (collection, source type) -> (store version, chunks, index)
_cache: dict[tuple[str, str | None], tuple[int, list[dict], BM25Okapi | None]] = {}


def keyword_search(collection_name: str, query: str, n: int, source_type: str | None = None) -> list[dict]:
    key = (collection_name, source_type)
    current = version(collection_name)
    cached = _cache.get(key)
    if cached is None or cached[0] != current:
        items = all_chunks(collection_name, source_type)
        index = BM25Okapi([tokenize(i["text"]) for i in items]) if items else None
        cached = _cache[key] = (current, items, index)
    _, items, index = cached
    if index is None:
        return []
    scores = index.get_scores(tokenize(query))
    ranked = sorted(range(len(items)), key=lambda i: scores[i], reverse=True)
    return [items[i] for i in ranked[:n] if scores[i] > 0]
