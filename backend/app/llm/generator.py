import structlog
from collections.abc import Iterator
from app.llm.client import _extra, get_client, verify_ollama_model  # noqa: F401
from app.models.chunk import Chunk

log = structlog.get_logger(__name__)

_MAX_CONTEXT_CHUNKS = 8


def _active_model() -> str:
    from app.config import settings
    if settings.llm_provider == "ollama":
        return settings.ollama_model
    return settings.openai_model


def _label(n: int, c: Chunk) -> str:
    meta = c.metadata or {}
    if c.source_type != "code" or "start_line" not in meta:
        where = f", page {c.page}" if c.page else ""
        where += f", section {meta['section']}" if meta.get("section") else ""
        return f"[{n}] (source: {c.source}{where})\n{c.text}"
    first = int(meta["start_line"])
    # numbered lines, so the model can point at one
    body = "\n".join(f"{first + i} | {line}" for i, line in enumerate(c.text.split("\n")))
    what = f", {meta['kind']} {meta['symbol']}" if meta.get("symbol") else ""
    return f"[{n}] (code: {meta.get('path', c.source)}:{first}-{meta.get('end_line', first)}{what})\n{body}"


def _build_messages(query: str, chunks: list[Chunk]) -> list[dict]:
    context = "\n\n".join(_label(i + 1, c) for i, c in enumerate(chunks[:_MAX_CONTEXT_CHUNKS]))
    return [
        {
            "role": "system",
            "content": (
                "You are a developer knowledge assistant. Answer using only the "
                "provided context. Cite sources as [N] inline. Only for sources marked "
                "'code:', also write the place as `path:line` in backticks, using the "
                "line numbers shown. If the context doesn't answer the question, say so."
            ),
        },
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"},
    ]


def generate_answer(query: str, chunks: list[Chunk]) -> tuple[str, list[str]]:
    context_chunks = chunks[:_MAX_CONTEXT_CHUNKS]
    response = get_client().chat.completions.create(
        model=_active_model(),
        messages=_build_messages(query, context_chunks),
        temperature=0.2,
        **_extra(),
    )
    answer = response.choices[0].message.content or ""
    citations = [c.id for c in context_chunks]
    log.debug("generated answer", provider=_active_model(), citations=len(citations))
    return answer, citations


def stream_answer(query: str, chunks: list[Chunk]) -> Iterator[str]:
    context_chunks = chunks[:_MAX_CONTEXT_CHUNKS]
    stream = get_client().chat.completions.create(
        model=_active_model(),
        messages=_build_messages(query, context_chunks),
        temperature=0.2,
        stream=True,
        **_extra(),
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta
