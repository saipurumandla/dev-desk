# chromadb 0.4 to 1.x, run once: python -m app.store.migrate
import shutil
import sys

from app.config import settings
from app.embed.embedder import embed_texts
from app.store import vector_store
from app.store.migrate_reader import is_old_store, read_old_store

_BATCH = 64


def migrate() -> dict[str, int]:
    path = settings.chroma_path
    if not is_old_store(path):
        print(f"{path} is not a chromadb 0.4 store, nothing to do")
        return {}
    old = read_old_store(path)
    backup = path.with_name(path.name + "-0.4-backup")
    if backup.exists():
        sys.exit(f"{backup} already exists, move it away first")
    shutil.move(str(path), str(backup))
    print(f"old store moved to {backup}")

    vector_store._client = None
    client = vector_store.get_client()
    counts: dict[str, int] = {}
    for name, records in old.items():
        col = client.get_or_create_collection(name, metadata=vector_store._COLLECTION_METADATA)
        for i in range(0, len(records), _BATCH):
            batch = records[i : i + _BATCH]
            col.upsert(
                ids=[r.id for r in batch],
                documents=[r.document for r in batch],
                embeddings=embed_texts([r.document for r in batch]),
                metadatas=[r.metadata or None for r in batch],
            )
        counts[name] = col.count()
        if counts[name] != len(records):
            sys.exit(f"{name}: expected {len(records)} chunks, got {counts[name]}. Old store kept at {backup}")
        print(f"{name}: {counts[name]} chunks re-embedded with {settings.embed_model}")
    return counts


if __name__ == "__main__":
    migrate()
