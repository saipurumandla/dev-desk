import hashlib
import re
from app.models.chunk import Chunk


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

    # size counts words, line breaks stay for logs
    tokens = re.findall(r"\n+|[^\s]+", text)
    words = [i for i, t in enumerate(tokens) if not t.startswith("\n")]
    if not words:
        return []

    chunks: list[Chunk] = []
    start = 0

    while start < len(words):
        end = start + chunk_size
        piece = tokens[words[start]:words[min(end, len(words)) - 1] + 1]
        idx = len(chunks)
        chunk_id = hashlib.sha256(f"{source}{idx}".encode()).hexdigest()
        chunks.append(Chunk(id=chunk_id, text=_join(piece), source=source, chunk_idx=idx))
        if end >= len(words):
            break
        start = end - overlap

    return chunks


def _join(tokens: list[str]) -> str:
    out = ""
    for t in tokens:
        if t.startswith("\n"):
            out += "\n\n" if len(t) > 1 else "\n"
        else:
            out += t if not out or out.endswith("\n") else f" {t}"
    return out


def chunk_lines(text: str, source: str, max_lines: int = 60, overlap: int = 10) -> list[Chunk]:
    # for code: whole lines, text kept exactly
    lines = text.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    chunks: list[Chunk] = []
    start = 0
    while start < len(lines):
        end = min(start + max_lines, len(lines))
        body = "\n".join(lines[start:end])
        if body.strip():
            idx = len(chunks)
            chunk_id = hashlib.sha256(f"{source}{idx}".encode()).hexdigest()
            meta = {"start_line": str(start + 1), "end_line": str(end)}
            chunks.append(Chunk(id=chunk_id, text=body, source=source, chunk_idx=idx, metadata=meta))
        if end == len(lines):
            break
        start = end - overlap
    return chunks
