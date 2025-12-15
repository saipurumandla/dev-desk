import structlog
from collections.abc import Iterator
from openai import OpenAI
from app.models.chunk import Chunk

log = structlog.get_logger(__name__)

_MAX_CONTEXT_CHUNKS = 8
_client: OpenAI | None = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        from app.config import settings
        if settings.llm_provider == "ollama":
            _client = OpenAI(base_url=settings.ollama_base_url, api_key="ollama")
        else:
            _client = OpenAI()
    return _client


def verify_ollama_model() -> None:
    from app.config import settings
    client = get_client()
    try:
        available = {m.id for m in client.models.list().data}
    except Exception as exc:
        raise RuntimeError(
            f"Could not reach Ollama at {settings.ollama_base_url}: {exc}"
        ) from exc
    if settings.ollama_model not in available:
        raise RuntimeError(
            f"Model '{settings.ollama_model}' is not pulled in Ollama. "
            f"Run: ollama pull {settings.ollama_model}\n"
            f"Available: {sorted(available) or '(none)'}"
        )
    log.info("ollama model verified", model=settings.ollama_model)


def _active_model() -> str:
    from app.config import settings
    if settings.llm_provider == "ollama":
        return settings.ollama_model
    return settings.openai_model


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
        model=_active_model(),
        messages=_build_messages(query, context_chunks),
        temperature=0.2,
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
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta
