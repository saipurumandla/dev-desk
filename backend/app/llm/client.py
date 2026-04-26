import structlog
from openai import OpenAI

log = structlog.get_logger(__name__)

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


def _extra() -> dict:
    from app.config import settings
    # ollama openai api only take reasoning_effort for this
    if settings.llm_provider == "ollama" and not settings.ollama_think:
        return {"reasoning_effort": "none"}
    return {}
