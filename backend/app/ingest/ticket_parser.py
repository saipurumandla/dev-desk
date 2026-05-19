import json
from dataclasses import dataclass
from pathlib import Path
from app.ingest.base_parser import BaseParser


@dataclass
class TicketRecord:
    number: int
    title: str
    body: str
    state: str
    labels: list[str]


class TicketParser(BaseParser):
    def parse(self, path: Path) -> list[str]:
        raw = json.loads(path.read_text(encoding="utf-8"))
        issues = raw if isinstance(raw, list) else [raw]
        return [self._format(self._to_record(i)) for i in issues]

    def _to_record(self, issue: dict) -> TicketRecord:
        return TicketRecord(
            number=issue.get("number", 0),
            title=issue.get("title", ""),
            body=issue.get("body", "") or "",
            state=issue.get("state", "open"),
            # api gives {"name": ..}, exports often plain strings
            labels=[lb.get("name", "") if isinstance(lb, dict) else str(lb) for lb in issue.get("labels", [])],
        )

    def _format(self, r: TicketRecord) -> str:
        parts = [f"#{r.number} {r.title}", f"state: {r.state}"]
        if r.labels:
            parts.append(f"labels: {', '.join(r.labels)}")
        if r.body:
            parts.append(r.body)
        return "\n".join(parts)
