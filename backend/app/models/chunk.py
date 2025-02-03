from dataclasses import dataclass, field
from app.models.source import SourceType


@dataclass(frozen=True)
class Chunk:
    id: str
    text: str
    source: str
    chunk_idx: int
    score: float | None = None
    page: int | None = None
    source_type: SourceType = "document"
    metadata: dict[str, str] = field(default_factory=dict)
    vector_score: float | None = None
    bm25_score: float | None = None
    rerank_score: float | None = None
