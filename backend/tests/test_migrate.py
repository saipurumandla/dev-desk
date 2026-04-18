import sqlite3
from pathlib import Path
from unittest.mock import patch

import pytest

from app.config import settings
from app.store import migrate as migrate_mod
from app.store import vector_store
from app.store.migrate_reader import is_old_store, read_old_store

# smallest part of the chromadb 0.4 schema the reader touches
_OLD_SCHEMA = """
CREATE TABLE collections (id TEXT, name TEXT, topic TEXT, dimension INT, database_id TEXT);
CREATE TABLE segments (id TEXT, type TEXT, scope TEXT, topic TEXT, collection TEXT);
CREATE TABLE embeddings (id INTEGER PRIMARY KEY, segment_id TEXT, embedding_id TEXT, seq_id BLOB, created_at TEXT);
CREATE TABLE embedding_metadata (id INT, key TEXT, string_value TEXT, int_value INT, float_value REAL, bool_value INT);
"""


def _old_store(path: Path) -> Path:
    path.mkdir()
    db = sqlite3.connect(path / "chroma.sqlite3")
    db.executescript(_OLD_SCHEMA)
    db.execute("INSERT INTO collections VALUES ('c1', 'proj-abc12345', 't', 768, 'd')")
    db.execute("INSERT INTO collections VALUES ('c2', 'empty-col', 't', 768, 'd')")
    db.execute("INSERT INTO segments VALUES ('s1', 'sqlite', 'METADATA', 't', 'c1')")
    db.execute("INSERT INTO segments VALUES ('s2', 'hnsw', 'VECTOR', 't', 'c1')")
    db.execute("INSERT INTO embeddings VALUES (1, 's1', 'chunk-a', x'01', 'now')")
    db.execute("INSERT INTO embeddings VALUES (2, 's1', 'chunk-b', x'02', 'now')")
    rows = [
        (1, "chroma:document", "ERROR timeout calling billing", None, None, None),
        (1, "source", "api.log", None, None, None),
        (1, "chunk_idx", None, 3, None, None),
        (1, "indexed_at", "2026-03-01T10:00:00", None, None, None),
        (1, "connector_id", "conn-1", None, None, None),
        (1, "chroma:id", "ignored", None, None, None),
        (2, "chroma:document", "how to rotate keys", None, None, None),
        (2, "score_hint", None, None, 0.5, None),
        (2, "pinned", None, None, None, 1),
    ]
    db.executemany("INSERT INTO embedding_metadata VALUES (?,?,?,?,?,?)", rows)
    db.commit()
    db.close()
    return path


def test_reads_documents_and_typed_metadata(tmp_path):
    store = _old_store(tmp_path / "chroma_data")
    assert is_old_store(store)
    old = read_old_store(store)
    assert set(old) == {"proj-abc12345", "empty-col"}
    a, b = old["proj-abc12345"]
    assert (a.id, a.document) == ("chunk-a", "ERROR timeout calling billing")
    assert a.metadata == {"source": "api.log", "chunk_idx": 3, "indexed_at": "2026-03-01T10:00:00", "connector_id": "conn-1"}
    assert b.metadata == {"score_hint": 0.5, "pinned": True}


def test_not_old_when_missing(tmp_path):
    assert not is_old_store(tmp_path)


@pytest.fixture
def chroma_at(tmp_path, monkeypatch):
    path = tmp_path / "chroma_data"
    monkeypatch.setattr(settings, "chroma_path", path)
    monkeypatch.setattr(vector_store, "_client", None)
    yield path
    vector_store._client = None


def test_migrate_reembeds_into_new_store_and_keeps_backup(chroma_at):
    _old_store(chroma_at)
    with patch.object(migrate_mod, "embed_texts", side_effect=lambda t: [[0.1, 0.2, 0.3]] * len(t)):
        counts = migrate_mod.migrate()
    assert counts == {"proj-abc12345": 2, "empty-col": 0}
    assert (chroma_at.parent / "chroma_data-0.4-backup" / "chroma.sqlite3").exists()
    assert not is_old_store(chroma_at)
    got = vector_store.get_client().get_collection("proj-abc12345").get(ids=["chunk-a"], include=["metadatas", "documents"])
    assert got["documents"] == ["ERROR timeout calling billing"]
    assert got["metadatas"][0]["connector_id"] == "conn-1"
    assert migrate_mod.migrate() == {}


def test_migrate_refuses_to_overwrite_backup(chroma_at):
    _old_store(chroma_at)
    (chroma_at.parent / "chroma_data-0.4-backup").mkdir()
    with pytest.raises(SystemExit):
        migrate_mod.migrate()
    assert is_old_store(chroma_at)
