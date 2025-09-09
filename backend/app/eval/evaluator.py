import re
import structlog
from dataclasses import dataclass
from app.models.chunk import Chunk

log = structlog.get_logger(__name__)


@dataclass
class EvalResult:
    faithfulness: float
    context_precision: float


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"\b\w+\b", text.lower()))


def faithfulness(answer: str, chunks: list[Chunk]) -> float:
    if not answer or not chunks:
        return 0.0
    answer_tokens = _tokenize(answer)
    context_tokens: set[str] = set()
    for c in chunks:
        context_tokens |= _tokenize(c.text)
    if not answer_tokens:
        return 0.0
    overlap = answer_tokens & context_tokens
    return len(overlap) / len(answer_tokens)


def context_precision(query: str, chunks: list[Chunk]) -> float:
    if not chunks:
        return 0.0
    query_tokens = _tokenize(query)
    if not query_tokens:
        return 0.0
    relevant = sum(
        1 for c in chunks
        if _tokenize(c.text) & query_tokens
    )
    return relevant / len(chunks)


def evaluate(
    query: str,
    answer: str,
    chunks: list[Chunk],
) -> EvalResult:
    faith = faithfulness(answer, chunks)
    prec = context_precision(query, chunks)
    log.info("eval", faithfulness=round(faith, 4), context_precision=round(prec, 4))
    return EvalResult(faithfulness=faith, context_precision=prec)
