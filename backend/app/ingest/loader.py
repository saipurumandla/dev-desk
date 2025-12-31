import logging
from pathlib import Path
from pypdf import PdfReader

logger = logging.getLogger(__name__)

_SUPPORTED = {".pdf", ".txt", ".md", ".log", ".json"}


def load_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _load_pdf(path)
    if suffix in _SUPPORTED:
        return path.read_text(encoding="utf-8", errors="replace")
    raise ValueError(f"unsupported file type: {suffix}")


def _load_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    pages: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        pages.append(text)
    logger.debug("loaded pdf %s pages=%d", path.name, len(pages))
    return "\n".join(pages)
