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
# bumped on writes, the keyword index rebuilds then
_versions: dict[str, int] = {}


def version(collection_name: str) -> int:
    return _versions.get(collection_name, 0)


def _changed(collection_name: str) -> None:
    _versions[collection_name] = version(collection_name) + 1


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
            {"source": c.source, "chunk_idx": c.chunk_idx, "source_type": c.source_type, **c.metadata,
             **({"page": c.page} if c.page is not None else {})}
            for c in chunks
        ],
    )
    _changed(collection_name)
    logger.debug("upserted %d chunks into collection %s", len(chunks), collection_name)


def delete_chunks(collection_name: str, chunk_ids: list[str]) -> None:
    if not chunk_ids:
        return
    col = get_client().get_or_create_collection(collection_name, metadata=_COLLECTION_METADATA)
    col.delete(ids=chunk_ids)
    _changed(collection_name)
    logger.debug("deleted %d chunks from collection %s", len(chunk_ids), collection_name)


def delete_source(collection_name: str, source: str) -> None:
    col = get_client().get_or_create_collection(collection_name, metadata=_COLLECTION_METADATA)
    col.delete(where={"source": {"$eq": source}})
    _changed(collection_name)


def source_metadata(collection_name: str, sources: list[str]) -> list[dict]:
    if not sources:
        return []
    col = get_client().get_or_create_collection(collection_name, metadata=_COLLECTION_METADATA)
    return col.get(where={"source": {"$in": sources}}, include=["metadatas"]).get("metadatas") or []


def code_symbols(collection_name: str, limit: int = 20000) -> list[dict]:
    col = get_client().get_or_create_collection(collection_name, metadata=_COLLECTION_METADATA)
    got = col.get(where={"source_type": {"$eq": "code"}}, include=["metadatas"], limit=limit)
    out = []
    for m in got.get("metadatas") or []:
        if m.get("symbol"):
            out.append(m)
        # "Worker.run:14-22;Worker.stop:24-30"
        for d in filter(None, str(m.get("defs", "")).split(";")):
            name, _, lines = d.rpartition(":")
            start, _, end = lines.partition("-")
            out.append({**m, "symbol": name, "kind": "method", "start_line": start, "end_line": end})
    return out


def source_chunks(collection_name: str, source: str) -> list[Chunk]:
    col = get_client().get_or_create_collection(collection_name, metadata=_COLLECTION_METADATA)
    got = col.get(where={"source": {"$eq": source}}, include=["documents", "metadatas"])
    out = []
    for cid, text, m in zip(got["ids"], got["documents"], got["metadatas"]):
        page = int(m["page"]) if "page" in m else None
        meta = {k: str(v) for k, v in m.items() if k in ("section", "page_end")}
        out.append(Chunk(id=cid, text=text, source=source, chunk_idx=int(m.get("chunk_idx", 0)), page=page,
                         source_type=m.get("source_type", "document"), metadata=meta))
    return sorted(out, key=lambda c: c.chunk_idx)


def log_chunks(collection_name: str, service: str, level: str, limit: int = 5000) -> list[dict]:
    col = get_client().get_or_create_collection(collection_name, metadata=_COLLECTION_METADATA)
    got = col.get(where={"$and": [{"service": {"$eq": service}}, {"level": {"$eq": level}}]},
                  include=["documents", "metadatas"], limit=limit)
    return [{"id": i, "text": t, **m} for i, t, m in zip(got["ids"], got["documents"], got["metadatas"])]


def get_chunks_by_connector(
    collection_name: str,
    connector_id: str,
    before_date: str,
) -> list[dict]:
    col = get_client().get_or_create_collection(collection_name, metadata=_COLLECTION_METADATA)
    results = col.get(
        where={"$and": [
            {"connector_id": {"$eq": connector_id}},
            {"indexed_at": {"$lt": before_date}},
        ]},
        include=["documents", "metadatas"],
    )
    docs = results.get("documents", [])
    metas = results.get("metadatas", [])
    ids = results.get("ids", [])
    return [
        {"id": ids[i], "text": docs[i], "metadata": metas[i]}
        for i in range(len(ids))
    ]


def all_chunks(collection_name: str, source_type: str | None = None) -> list[dict]:
    col = get_client().get_or_create_collection(collection_name, metadata=_COLLECTION_METADATA)
    where = {"source_type": {"$eq": source_type}} if source_type else None
    got = col.get(where=where, include=["documents", "metadatas"])
    return [{"text": t, "source": m.get("source", ""), "chunk_idx": int(m.get("chunk_idx", 0)),
             "source_type": m.get("source_type", "document"), "metadata": m}
            for t, m in zip(got["documents"], got["metadatas"])]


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
            "metadata": metas[i],
            "distance": distances[i],
        }
        for i in range(len(docs))
    ]
