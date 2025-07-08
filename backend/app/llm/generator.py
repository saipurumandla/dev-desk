import logging
from collections.abc import Iterator
from openai import OpenAI
from app.models.chunk import Chunk

logger = logging.getLogger(__name__)

_client: OpenAI | None = None
_MODEL = "gpt-4o-mini"
_MAX_CONTEXT_CHUNKS = 8


def get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI()
    return _client


def _build_messages(query: str, chunks: list[Chunk]) -> list[dict]:
    context = "\n\n".join(
        f"[{i+1}] (source: {c.source})\n{c.text}"
        for i, c in enumerate(chunks[:_MAX_CONTEXT_CHUNKS])
    )
    return [
        {
            "role": "system",
            "content": (
                "You are a developer knowledge assistant. Answer using only the "
                "provided context. Cite sources as [N] inline. If the context "
                "doesn't answer the question, say so."
            ),
        },
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"},
    ]


def generate_answer(query: str, chunks: list[Chunk]) -> tuple[str, list[str]]:
    context_chunks = chunks[:_MAX_CONTEXT_CHUNKS]
    response = get_client().chat.completions.create(
        model=_MODEL,
        messages=_build_messages(query, context_chunks),
        temperature=0.2,
    )
    answer = response.choices[0].message.content or ""
    citations = [c.id for c in context_chunks]
    logger.debug("generated answer citations=%d", len(citations))
    return answer, citations


def stream_answer(query: str, chunks: list[Chunk]) -> Iterator[str]:
    context_chunks = chunks[:_MAX_CONTEXT_CHUNKS]
    stream = get_client().chat.completions.create(
        model=_MODEL,
        messages=_build_messages(query, context_chunks),
        temperature=0.2,
        stream=True,
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta
