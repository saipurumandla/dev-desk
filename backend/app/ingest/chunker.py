import hashlib
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Chunk:
    id: str
    text: str
    source: str
    chunk_idx: int
    score: float | None = None


def chunk_text(
    text: str,
    source: str,
    chunk_size: int = 512,
    overlap: int = 64,
) -> list[Chunk]:
    if chunk_size < 100 or chunk_size > 2000:
        raise ValueError(f"chunk_size must be 100–2000, got {chunk_size}")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(f"overlap must be 0 <= overlap < chunk_size, got {overlap}")

    words = text.split()
    if not words:
        return []

    chunks: list[Chunk] = []
    start = 0

    while start < len(words):
        end = start + chunk_size
        window = words[start:end]
        text_slice = " ".join(window)
        idx = len(chunks)
        chunk_id = hashlib.sha256(f"{source}{idx}".encode()).hexdigest()
        chunks.append(
            Chunk(id=chunk_id, text=text_slice, source=source, chunk_idx=idx)
        )
        if end >= len(words):
            break
        start = end - overlap

    return chunks
