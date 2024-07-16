from dataclasses import dataclass, field


@dataclass(frozen=True)
class Chunk:
    id: str
    text: str
    source: str
    chunk_idx: int
    score: float | None = None
    page: int | None = None
