import re
from pathlib import Path
from app.ingest.base_parser import BaseParser

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)


class MarkdownParser(BaseParser):
    def parse(self, path: Path) -> list[str]:
        content = path.read_text(encoding="utf-8", errors="replace")
        return self._split_sections(content)

    def _split_sections(self, content: str) -> list[str]:
        # split yields: [preamble, hashes, title, body, hashes, title, body, ...]
        parts = _HEADING_RE.split(content)
        sections: list[str] = []
        heading_stack: list[str] = []

        if parts[0].strip():
            sections.append(parts[0].strip())

        i = 1
        while i + 2 <= len(parts) - 1:
            hashes, title, body = parts[i], parts[i + 1], parts[i + 2]
            level = len(hashes)
            heading_stack = [h for h in heading_stack if len(h.split()[0]) < level]
            heading_stack.append(f"{'#' * level} {title}")
            breadcrumb = " > ".join(h.lstrip("# ") for h in heading_stack)
            text = f"[{breadcrumb}]\n{body.strip()}"
            if text.strip():
                sections.append(text)
            i += 3

        return [s for s in sections if s.strip()]
