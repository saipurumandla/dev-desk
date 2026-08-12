import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
import respx
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.llm import whole_doc
from app.llm.whole_doc import ask_document, pages_of, parts
from app.models.chunk import Chunk


def chunk(i, page, text):
    return Chunk(id=f"c{i}", text=text, source="manual.pdf", chunk_idx=i, page=page)


DOC = [chunk(0, 1, "# Manual\n\nIntro."), chunk(1, 1, "Section one."), chunk(2, 2, "PL-1004 means timeout.")]


def test_pages_rebuilt_in_order():
    assert pages_of(list(reversed(DOC))) == [(1, "# Manual\n\nIntro.\n\nSection one."), (2, "PL-1004 means timeout.")]


def test_parts_respect_the_budget_and_cut_huge_pages():
    pages = [(1, "a" * 300), (2, "b" * 300), (3, "c" * 300)]
    assert [[p for p, _ in g] for g in parts(pages, budget=250)] == [[1, 2], [3]]
    huge = parts([(1, "x" * 3000)], budget=200)
    assert len(huge) == 5 and all(p == 1 for g in huge for p, _ in g)


async def run(chunks, replies, budget=16384):
    calls = []

    async def fake_stream(messages, num_ctx):
        calls.append((messages, num_ctx))
        for t in replies.pop(0):
            yield t

    with patch.object(whole_doc, "_stream", fake_stream), patch("app.config.settings.doc_max_context", budget):
        events = [e async for e in ask_document("what is PL-1004?", "manual.pdf", chunks)]
    return events, calls


async def test_small_document_is_sent_whole():
    events, calls = await run(DOC, [["It is a ", "timeout (p. 2)."]])
    assert events[0] == {"mode": "whole", "parts": 1, "pages": 2, "tokens": events[0]["tokens"]}
    assert "".join(e["token"] for e in events[1:]) == "It is a timeout (p. 2)."
    [(msgs, num_ctx)] = calls
    assert "--- page 2 ---\nPL-1004 means timeout." in msgs[1]["content"]
    assert num_ctx < 16384  # only as much context as the text needs


async def test_big_document_is_read_in_parts_then_answered():
    big = [chunk(i, i + 1, f"page {i + 1} " + "word " * 900) for i in range(4)]
    events, calls = await run(big, [["note a (p. 1)"], ["nothing here"], ["note c (p. 3)"], ["note d"], ["answer (p. 1)"]], budget=4000)
    assert events[0]["mode"] == "parts" and events[0]["parts"] == 4
    assert [e["progress"] for e in events if "progress" in e] == [f"reading part {i} of 4" for i in range(1, 5)]
    final = calls[-1][0][1]["content"]
    assert "Notes from part 1:\nnote a (p. 1)" in final and "note c (p. 3)" in final
    assert events[-1] == {"token": "answer (p. 1)"}


@respx.mock
async def test_ollama_native_api_gets_context_size_and_no_thinking(monkeypatch):
    monkeypatch.setattr("app.config.settings.llm_provider", "ollama")
    monkeypatch.setattr("app.config.settings.ollama_base_url", "http://ollama:11434/v1")
    body = "\n".join(json.dumps({"message": {"content": t}}) for t in ["Hel", "lo"]) + "\n"
    route = respx.post("http://ollama:11434/api/chat").mock(return_value=httpx.Response(200, text=body))
    got = [t async for t in whole_doc._stream([{"role": "user", "content": "hi"}], 9000)]
    assert got == ["Hel", "lo"]
    sent = json.loads(route.calls[0].request.content)
    assert sent["options"]["num_ctx"] == 9000 and sent["think"] is False and sent["stream"] is True


async def api(method, path, chunks, **kw):
    from app.api.documents import router
    app = FastAPI()
    app.include_router(router)
    with patch("app.api.documents.get_project", AsyncMock(return_value=SimpleNamespace(collection_name="col"))), \
         patch("app.api.documents.source_chunks", return_value=chunks):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            return await c.request(method, path, **kw)


async def test_api_lists_parts_and_streams_answer():
    resp = await api("GET", "/documents/p1?source=manual.pdf", DOC)
    assert [(c["page"], c["chunk_idx"]) for c in resp.json()] == [(1, 0), (1, 1), (2, 2)]

    async def fake(question, name, chunks):
        yield {"mode": "whole", "parts": 1, "pages": 2, "tokens": 10}
        yield {"token": "ok"}

    with patch("app.api.documents.ask_document", fake):
        resp = await api("POST", "/documents/p1/ask", DOC, json={"source": "manual.pdf", "question": "what?"})
    assert '"mode": "whole"' in resp.text and '"token": "ok"' in resp.text and resp.text.rstrip().endswith("[DONE]")
    missing = await api("GET", "/documents/p1?source=nope.pdf", [])
    assert missing.status_code == 404
