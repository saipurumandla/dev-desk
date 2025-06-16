import time
import pytest
from app.retrieve.cache import (
    cache_key, get_cached, set_cached, invalidate, clear_all, _TTL_SECONDS
)


@pytest.fixture(autouse=True)
def reset():
    clear_all()
    yield
    clear_all()


def test_cache_miss_returns_none():
    assert get_cached("nonexistent") is None


def test_set_and_get():
    set_cached("key1", [1, 2, 3])
    assert get_cached("key1") == [1, 2, 3]


def test_cache_key_format():
    key = cache_key("error 404", "my-collection", 5, "log")
    assert "my-collection" in key
    assert "error 404" in key
    assert "log" in key


def test_cache_key_none_source_type():
    key = cache_key("q", "col", 5, None)
    assert "None" in key or key.count(":") >= 3


def test_invalidate_removes_collection_keys():
    set_cached("col1:5:None:q1", "result1")
    set_cached("col1:5:None:q2", "result2")
    set_cached("col2:5:None:q1", "other")
    invalidate("col1")
    assert get_cached("col1:5:None:q1") is None
    assert get_cached("col1:5:None:q2") is None
    assert get_cached("col2:5:None:q1") == "other"


def test_expired_entry_returns_none(monkeypatch):
    set_cached("exp-key", "value")
    monkeypatch.setattr("app.retrieve.cache._TTL_SECONDS", -1)
    assert get_cached("exp-key") is None


def test_overwrite_existing_key():
    set_cached("dup", "v1")
    set_cached("dup", "v2")
    assert get_cached("dup") == "v2"
