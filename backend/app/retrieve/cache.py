import time
from functools import lru_cache
from typing import Any

_TTL_SECONDS = 300
_store: dict[str, tuple[Any, float]] = {}
_MAX_SIZE = 256


def _evict_expired() -> None:
    now = time.monotonic()
    expired = [k for k, (_, ts) in _store.items() if now - ts > _TTL_SECONDS]
    for k in expired:
        del _store[k]
    if len(_store) > _MAX_SIZE:
        oldest = sorted(_store.items(), key=lambda x: x[1][1])
        for k, _ in oldest[: len(_store) - _MAX_SIZE]:
            del _store[k]


def cache_key(query: str, collection: str, top_k: int, source_type: str | None) -> str:
    return f"{collection}:{top_k}:{source_type}:{query}"


def get_cached(key: str) -> Any | None:
    entry = _store.get(key)
    if entry is None:
        return None
    value, ts = entry
    if time.monotonic() - ts > _TTL_SECONDS:
        del _store[key]
        return None
    return value


def set_cached(key: str, value: Any) -> None:
    _evict_expired()
    _store[key] = (value, time.monotonic())


def invalidate(collection: str) -> None:
    keys = [k for k in _store if k.startswith(f"{collection}:")]
    for k in keys:
        del _store[k]


def clear_all() -> None:
    _store.clear()
