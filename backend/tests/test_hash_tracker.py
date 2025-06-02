import pytest
from app.ingest.hash_tracker import compute_hash, is_changed, record_hash, init_hash_db


@pytest.fixture(autouse=True)
async def setup_db(tmp_path, monkeypatch):
    from app import config
    monkeypatch.setattr(config.settings, "db_path", tmp_path / "test.db")
    await init_hash_db()


def test_compute_hash_deterministic():
    content = b"hello world"
    assert compute_hash(content) == compute_hash(content)


def test_compute_hash_differs():
    assert compute_hash(b"aaa") != compute_hash(b"bbb")


async def test_new_file_is_changed():
    assert await is_changed("file.txt", b"some content") is True


async def test_unchanged_file_not_changed():
    content = b"stable content"
    await record_hash("stable.txt", content)
    assert await is_changed("stable.txt", content) is False


async def test_modified_file_is_changed():
    await record_hash("mod.txt", b"v1")
    assert await is_changed("mod.txt", b"v2") is True


async def test_record_hash_upserts():
    await record_hash("upsert.txt", b"v1")
    await record_hash("upsert.txt", b"v2")
    assert await is_changed("upsert.txt", b"v2") is False
    assert await is_changed("upsert.txt", b"v1") is True
