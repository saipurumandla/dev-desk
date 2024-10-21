import json
from pathlib import Path
from app.ingest.base_parser import BaseParser


class LogParser(BaseParser):
    def parse(self, path: Path) -> list[str]:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return [self._normalize(line) for line in lines if line.strip()]

    def _normalize(self, line: str) -> str:
        try:
            obj = json.loads(line)
            parts = []
            for key in ("timestamp", "time", "ts", "level", "severity", "message", "msg", "error"):
                if key in obj:
                    parts.append(f"{key}={obj[key]}")
            return " ".join(parts) if parts else line
        except (json.JSONDecodeError, ValueError):
            return line
