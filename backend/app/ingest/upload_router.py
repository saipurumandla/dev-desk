import json
from pathlib import Path

from app.ingest.loader import load_file
from app.ingest.log_parser import LogParser
from app.ingest.markdown_parser import MarkdownParser
from app.ingest.ticket_parser import TicketParser
from app.models.source import SourceType


def _looks_like_issues(path: Path) -> bool:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        return False
    items = raw if isinstance(raw, list) else [raw]
    return bool(items) and all(isinstance(i, dict) and ("title" in i or "number" in i) for i in items)


def parse_upload(path: Path, name: str) -> tuple[SourceType, str]:
    suffix = Path(name).suffix.lower()
    if suffix == ".log":
        return "log", "\n".join(LogParser().parse(path))
    if suffix == ".json" and _looks_like_issues(path):
        return "ticket", "\n\n".join(TicketParser().parse(path))
    if suffix == ".md":
        return "note", "\n\n".join(MarkdownParser().parse(path))
    return "document", load_file(path)
