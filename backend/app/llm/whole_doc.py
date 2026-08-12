import json
from collections.abc import AsyncIterator

import httpx
from starlette.concurrency import iterate_in_threadpool

from app.config import settings
from app.llm.client import _extra, get_client
from app.models.chunk import Chunk

ANSWER_ROOM = 2048
_SYSTEM = (
    "You answer questions about one document. Use only the document text. "
    "Pages are marked like '--- page 3 ---'. After each claim cite its page as (p. 3). "
    "If the document does not answer the question, say so."
)
_NOTES = (
    "You read one part of a longer document. Write short notes with everything in this part "
    "that helps answer the question, each note ending with its page as (p. 3). "
    "If nothing helps, write 'nothing here'."
)


def estimate_tokens(text: str) -> int:
    # ~4 chars a token in English; 3 is the safe side
    return len(text) // 3 + 1


def pages_of(chunks: list[Chunk]) -> list[tuple[int | None, str]]:
    pages: dict[int | None, list[str]] = {}
    for c in sorted(chunks, key=lambda c: c.chunk_idx):
        pages.setdefault(c.page, []).append(c.text)
    return [(p, "\n\n".join(parts)) for p, parts in pages.items()]


def render(pages: list[tuple[int | None, str]]) -> str:
    return "\n\n".join(f"--- page {p} ---\n{t}" if p else t for p, t in pages)


def parts(pages: list[tuple[int | None, str]], budget: int) -> list[list[tuple[int | None, str]]]:
    out: list[list[tuple[int | None, str]]] = [[]]
    used = 0
    for page, text in pages:
        cost = estimate_tokens(text) + 10
        if cost > budget:
            # one huge page: cut it by characters
            step = budget * 3
            pieces = [(page, text[i:i + step]) for i in range(0, len(text), step)]
        else:
            pieces = [(page, text)]
        for piece in pieces:
            c = estimate_tokens(piece[1]) + 10
            if out[-1] and used + c > budget:
                out.append([])
                used = 0
            out[-1].append(piece)
            used += c
    return [p for p in out if p]


async def _stream(messages: list[dict], num_ctx: int) -> AsyncIterator[str]:
    if settings.llm_provider == "ollama":
        # ollama openai endpoint ignores num_ctx, native does not
        base = settings.ollama_base_url.removesuffix("/").removesuffix("/v1")
        body = {"model": settings.ollama_model, "messages": messages, "stream": True,
                "think": settings.ollama_think, "options": {"num_ctx": num_ctx, "temperature": 0.2}}
        async with httpx.AsyncClient(timeout=httpx.Timeout(600, connect=10)) as client:
            async with client.stream("POST", f"{base}/api/chat", json=body) as resp:
                if resp.status_code != 200:
                    raise RuntimeError(f"ollama answered {resp.status_code}: {(await resp.aread())[:200]!r}")
                async for line in resp.aiter_lines():
                    if line:
                        part = json.loads(line)
                        if part.get("error"):
                            raise RuntimeError(part["error"])
                        if text := part.get("message", {}).get("content"):
                            yield text
        return
    stream = get_client().chat.completions.create(
        model=settings.openai_model, messages=messages, temperature=0.2, stream=True, **_extra())
    async for chunk in iterate_in_threadpool(iter(stream)):
        if chunk.choices and (delta := chunk.choices[0].delta.content):
            yield delta


async def ask_document(question: str, name: str, chunks: list[Chunk]) -> AsyncIterator[dict]:
    pages = pages_of(chunks)
    budget = settings.doc_max_context - ANSWER_ROOM - estimate_tokens(_SYSTEM + question) - 200
    groups = parts(pages, budget)
    yield {"mode": "whole" if len(groups) == 1 else "parts", "parts": len(groups),
           "pages": sum(1 for p, _ in pages if p), "tokens": sum(estimate_tokens(t) for _, t in pages)}
    if len(groups) == 1:
        text = render(groups[0])
    else:
        notes = []
        for i, group in enumerate(groups, start=1):
            yield {"progress": f"reading part {i} of {len(groups)}"}
            msgs = [{"role": "system", "content": _NOTES},
                    {"role": "user", "content": f"Question: {question}\n\nDocument {name}, part {i}:\n{render(group)}"}]
            notes.append("".join([t async for t in _stream(msgs, settings.doc_max_context)]))
        text = "\n\n".join(f"Notes from part {i}:\n{n}" for i, n in enumerate(notes, start=1))
    msgs = [{"role": "system", "content": _SYSTEM},
            {"role": "user", "content": f"Document {name}:\n\n{text}\n\nQuestion: {question}"}]
    need = min(settings.doc_max_context, estimate_tokens(msgs[1]["content"] + _SYSTEM) + ANSWER_ROOM)
    async for token in _stream(msgs, need):
        yield {"token": token}
