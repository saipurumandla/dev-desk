import time

import structlog

from app.eval.evaluator import faithfulness
from app.history.store import record_query
from app.models.chunk import Chunk

log = structlog.get_logger(__name__)


def source_names(chunks: list[Chunk]) -> list[str]:
    # file names, once each, in rank order
    return list(dict.fromkeys(c.source for c in chunks))


async def record_answer(project_id: str, query: str, answer: str, chunks: list[Chunk], started: float) -> None:
    try:
        await record_query(
            project_id,
            query,
            answer,
            source_names(chunks),
            int((time.monotonic() - started) * 1000),
            round(faithfulness(answer, chunks), 4),
        )
    except Exception as exc:
        # history is extra, a failed write must not break the answer
        log.warning("could not record query", project_id=project_id, error=str(exc))
