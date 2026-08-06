import hashlib
import re
from dataclasses import dataclass, field

from app.models.chunk import Chunk

MAX_WORDS = 350
_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*$")


@dataclass
class _Piece:
    text: str
    page: int | None
    section: str
    table: bool = False


@dataclass
class _Open:
    blocks: list[str] = field(default_factory=list)
    words: int = 0
    page: int | None = None
    page_end: int | None = None
    section: str = ""


def _blocks(page_text: str) -> list[tuple[str, bool]]:
    # blank lines split blocks; headings and tables stay whole
    out: list[tuple[str, bool]] = []
    lines = page_text.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif "<table" in line.lower():
            j = i
            while j < len(lines) - 1 and "</table>" not in lines[j].lower():
                j += 1
            out.append(("\n".join(lines[i:j + 1]).strip(), True))
            i = j + 1
        elif line.lstrip().startswith("|"):
            j = i
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                j += 1
            out.append(("\n".join(lines[i:j]).strip(), True))
            i = j
        elif _HEADING.match(line):
            out.append((line.strip(), False))
            i += 1
        else:
            j = i
            while j < len(lines) and lines[j].strip() and not _HEADING.match(lines[j]) \
                    and not lines[j].lstrip().startswith("|") and "<table" not in lines[j].lower():
                j += 1
            out.append(("\n".join(lines[i:j]).strip(), False))
            i = j
    return out


def _pieces(pages: list[str], numbered: bool) -> list[_Piece]:
    stack: list[tuple[int, str]] = []
    out: list[_Piece] = []
    for n, page in enumerate(pages, start=1):
        for text, table in _blocks(page):
            m = _HEADING.match(text) if not table and "\n" not in text else None
            if m:
                level = len(m.group(1))
                stack = [s for s in stack if s[0] < level] + [(level, m.group(2).strip())]
            section = " > ".join(t for _, t in stack)
            out.append(_Piece(text, n if numbered else None, section, table))
    return out


def chunk_document(pages: list[str], source: str, numbered: bool = True, max_words: int = MAX_WORDS) -> list[Chunk]:
    chunks: list[Chunk] = []
    cur = _Open()

    def flush() -> None:
        nonlocal cur
        if cur.blocks:
            idx = len(chunks)
            meta = {"section": cur.section} if cur.section else {}
            if cur.page_end and cur.page_end != cur.page:
                meta["page_end"] = str(cur.page_end)
            chunks.append(Chunk(id=hashlib.sha256(f"{source}{idx}".encode()).hexdigest(), text="\n\n".join(cur.blocks),
                                source=source, chunk_idx=idx, page=cur.page, metadata=meta))
        cur = _Open()

    for p in _pieces(pages, numbered):
        words = len(p.text.split())
        heading = bool(_HEADING.match(p.text)) and not p.table
        # a new section, or no room left: start a new chunk
        if cur.blocks and (heading or p.section != cur.section or cur.words + words > max_words):
            flush()
        if not cur.blocks:
            cur.page, cur.section = p.page, p.section
        cur.blocks.append(p.text)
        cur.words += words
        cur.page_end = p.page
        if words > max_words and not p.table:
            # one long paragraph: cut it by words, tables never
            cur.blocks.pop()
            cur.words -= words
            flush()
            parts = p.text.split()
            for a in range(0, len(parts), max_words):
                cur.page = cur.page_end = p.page
                cur.section = p.section
                cur.blocks = [" ".join(parts[a:a + max_words])]
                flush()
    flush()
    return chunks
