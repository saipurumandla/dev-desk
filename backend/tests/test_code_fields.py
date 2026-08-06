from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.retrieve import router
from app.retrieve.retriever import retrieve

RAW = [
    {"text": "def process(job_id):\n    ...", "source": "billing/app/worker.py", "chunk_idx": 1, "source_type": "code",
     "distance": 0.2, "metadata": {"source": "billing/app/worker.py", "path": "app/worker.py", "symbol": "process",
                                   "kind": "function", "start_line": "9", "end_line": "16", "commit": "c48bb37",
                                   "language": "python", "connector_id": "g1", "indexed_at": "2026-06-20"}},
    {"text": "restart the worker", "source": "runbook.md", "chunk_idx": 0, "source_type": "document",
     "distance": 0.4, "metadata": {"source": "runbook.md"}},
]


def test_retriever_keeps_code_fields_only():
    with patch("app.retrieve.retriever.query_collection", return_value=RAW), \
         patch("app.retrieve.retriever.embed_query", return_value=[0.1]):
        code, doc = retrieve("where are jobs failed", "col")
    assert code.metadata == {"path": "app/worker.py", "symbol": "process", "kind": "function", "start_line": "9",
                             "end_line": "16", "commit": "c48bb37", "language": "python",
                             "connector_id": "g1"}
    assert doc.metadata == {}


async def test_api_returns_code_fields():
    app = FastAPI()
    app.include_router(router)
    with patch("app.api.retrieve.get_project", AsyncMock(return_value=None)), \
         patch("app.retrieve.retriever.query_collection", return_value=RAW), \
         patch("app.retrieve.retriever.embed_query", return_value=[0.1]):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            body = (await c.post("/retrieve", json={"query": "failed jobs", "collection": "col-code-test"})).json()
    assert body[0]["path"] == "app/worker.py" and body[0]["start_line"] == 9 and body[0]["symbol"] == "process"
    assert body[1]["path"] is None and body[1]["source_type"] == "document"


def test_documents_keep_page_and_section():
    from app.llm.generator import _label
    raw = [{"text": "PL-1004 issuer timeout", "source": "gateway.pdf", "chunk_idx": 2, "source_type": "document",
            "distance": 0.3, "metadata": {"source": "gateway.pdf", "page": 3, "page_end": "4", "section": "Errors > Charge"}}]
    with patch("app.retrieve.retriever.query_collection", return_value=raw), \
         patch("app.retrieve.retriever.embed_query", return_value=[0.1]):
        [c] = retrieve("timeout", "col")
    assert c.page == 3 and c.metadata == {"section": "Errors > Charge", "page_end": "4"}
    assert _label(1, c).startswith("[1] (source: gateway.pdf, page 3, section Errors > Charge)")
