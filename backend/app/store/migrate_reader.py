import sqlite3
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class OldRecord:
    id: str
    document: str
    metadata: dict = field(default_factory=dict)


def is_old_store(chroma_path: Path) -> bool:
    db = chroma_path / "chroma.sqlite3"
    if not db.exists():
        return False
    with sqlite3.connect(db) as conn:
        cols = [r[1] for r in conn.execute("PRAGMA table_info('collections')")]
    # 0.4/0.5 had a topic column, 1.x does not
    return "topic" in cols


def read_old_store(chroma_path: Path) -> dict[str, list[OldRecord]]:
    # read sqlite direct, new chromadb cant open the old files
    conn = sqlite3.connect(f"file:{chroma_path / 'chroma.sqlite3'}?mode=ro", uri=True)
    try:
        out: dict[str, list[OldRecord]] = {
            name: [] for (name,) in conn.execute("SELECT name FROM collections")
        }
        rows = conn.execute(
            """
            SELECT c.name, e.id, e.embedding_id, m.key,
                   m.string_value, m.int_value, m.float_value, m.bool_value
            FROM embeddings e
            JOIN segments s ON s.id = e.segment_id AND s.scope = 'METADATA'
            JOIN collections c ON c.id = s.collection
            LEFT JOIN embedding_metadata m ON m.id = e.id
            ORDER BY c.name, e.id
            """
        )
        records: dict[tuple[str, int], OldRecord] = {}
        for name, rowid, emb_id, key, s, i, f, b in rows:
            rec = records.get((name, rowid))
            if rec is None:
                rec = records[(name, rowid)] = OldRecord(id=emb_id, document="")
                out[name].append(rec)
            if key is None:
                continue
            if key == "chroma:document":
                rec.document = s or ""
            elif not key.startswith("chroma:"):
                rec.metadata[key] = s if s is not None else i if i is not None else f if f is not None else bool(b)
        return out
    finally:
        conn.close()
