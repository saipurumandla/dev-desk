from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.symbols import rank, router
from app.models.chunk import Chunk


def meta(symbol, path="app/x.py", start="1"):
    return {"symbol": symbol, "kind": "function", "path": path, "start_line": start, "end_line": "9",
            "language": "python", "connector_id": "g1", "source": f"billing/{path}"}


SYMBOLS = [meta("processor_pool", start="40"), meta("Worker.process", "app/worker.py", "9"),
           meta("process", "app/jobs.py", "3"), meta("Process", "app/legacy.py", "5"), meta("reprocess_all", start="70")]


def test_rank_order():
    assert rank("process", "process") == 0
    assert rank("Worker.process", "process") == 0
    assert rank("Process", "process") == 1
    assert rank("processor_pool", "process") == 2
    assert rank("reprocess_all", "process") == 3
    assert rank("charge", "process") is None


async def search(q, similar=()):
    app = FastAPI()
    app.include_router(router)
    vector = MagicMock(return_value=list(similar))
    with patch("app.api.symbols.get_project", AsyncMock(return_value=SimpleNamespace(collection_name="col"))), \
         patch("app.api.symbols.code_symbols", return_value=SYMBOLS), \
         patch("app.api.symbols.retrieve", vector):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            return (await c.get(f"/symbols/p1?q={q}&limit=10")).json(), vector


async def test_exact_names_come_before_similar_code():
    weak = Chunk(id="w", text="x", source="billing/app/w.py", chunk_idx=0, source_type="code", score=0.1,
                 metadata={"symbol": "noise", "kind": "function", "path": "app/w.py", "start_line": "1", "end_line": "2"})
    sim = Chunk(id="s", text="def charge(): ...", source="billing/app/pay.py", chunk_idx=0, source_type="code", score=0.5,
                metadata={"symbol": "charge", "kind": "function", "path": "app/pay.py", "start_line": "1", "end_line": "4"})
    hits, vector = await search("process", similar=[sim, weak])
    assert [(h["symbol"], h["match"]) for h in hits] == [
        ("process", "exact"), ("Worker.process", "exact"), ("Process", "exact"),
        ("processor_pool", "prefix"), ("reprocess_all", "contains"), ("charge", "similar"),
    ]
    assert hits[1]["path"] == "app/worker.py" and hits[1]["start_line"] == 9
    assert vector.call_args.kwargs["source_type"] == "code"


async def test_query_is_required():
    app = FastAPI()
    app.include_router(router)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        assert (await c.get("/symbols/p1?q=")).status_code == 422


def test_methods_of_small_classes_are_searchable(tmp_path, monkeypatch):
    from app.ingest.code_chunker import chunk_code
    from app.store import vector_store
    code = "class RateLimiter:\n    def __init__(self):\n        self.n = 0\n\n    def allow(self, client):\n        return True\n"
    [chunk] = chunk_code(code, source="b/app/rl.py", path="app/rl.py")
    assert chunk.metadata["defs"] == "RateLimiter.__init__:2-3;RateLimiter.allow:5-6"
    meta = {**chunk.metadata, "source": chunk.source, "path": "app/rl.py"}

    class Col:
        def get(self, **_):
            return {"metadatas": [meta]}

    class Client:
        def get_or_create_collection(self, *a, **k):
            return Col()

    monkeypatch.setattr(vector_store, "get_client", lambda: Client())
    found = {(m["symbol"], m["kind"], m["start_line"]) for m in vector_store.code_symbols("col")}
    assert found == {("RateLimiter", "class", "1"), ("RateLimiter.__init__", "method", "2"), ("RateLimiter.allow", "method", "5")}
    assert rank("RateLimiter.allow", "allow") == 0
