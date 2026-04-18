import logging
from sentence_transformers import SentenceTransformer
from app.config import settings

logger = logging.getLogger(__name__)

_model: SentenceTransformer | None = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        logger.info("loading embedding model %s", settings.embed_model)
        _model = SentenceTransformer(settings.embed_model)
    return _model


def embed_query(query: str) -> list[float]:
    model = get_model()
    # qwen3-embedding and co want a prompt on queries only
    kwargs = {"prompt_name": "query"} if (model.prompts or {}).get("query") else {}
    return model.encode([query], convert_to_numpy=True, **kwargs)[0].tolist()


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    model = get_model()
    vectors = model.encode(texts, convert_to_numpy=True)
    return [v.tolist() for v in vectors]
