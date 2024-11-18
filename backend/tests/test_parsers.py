import json
import pytest
from pathlib import Path
from app.ingest.log_parser import LogParser
from app.ingest.ticket_parser import TicketParser
from app.ingest.markdown_parser import MarkdownParser


def test_log_parser_plain_lines(tmp_path: Path):
    f = tmp_path / "app.log"
    f.write_text("2024-10-21 ERROR db connection failed\n2024-10-21 INFO server started\n", encoding="utf-8")
    results = LogParser().parse(f)
    assert len(results) == 2
    assert "ERROR" in results[0]


def test_log_parser_json_lines(tmp_path: Path):
    f = tmp_path / "structured.log"
    lines = [
        json.dumps({"timestamp": "2024-10-21T10:00:00", "level": "ERROR", "message": "oops"}),
        json.dumps({"ts": "2024-10-21T10:01:00", "severity": "INFO", "msg": "ok"}),
    ]
    f.write_text("\n".join(lines), encoding="utf-8")
    results = LogParser().parse(f)
    assert len(results) == 2
    assert "level=ERROR" in results[0]
    assert "msg=ok" in results[1]


def test_log_parser_skips_blank_lines(tmp_path: Path):
    f = tmp_path / "sparse.log"
    f.write_text("line one\n\n\nline two\n", encoding="utf-8")
    results = LogParser().parse(f)
    assert len(results) == 2


def test_log_parser_mixed(tmp_path: Path):
    f = tmp_path / "mixed.log"
    f.write_text('{"level":"INFO","message":"started"}\nplain text line\n', encoding="utf-8")
    results = LogParser().parse(f)
    assert len(results) == 2
    assert "level=INFO" in results[0]
    assert results[1] == "plain text line"


def test_ticket_parser_list(tmp_path: Path):
    issues = [
        {"number": 42, "title": "Bug in login", "body": "Steps to reproduce...", "state": "open", "labels": [{"name": "bug"}]},
        {"number": 43, "title": "Add dark mode", "body": "Feature request", "state": "closed", "labels": []},
    ]
    f = tmp_path / "issues.json"
    f.write_text(json.dumps(issues), encoding="utf-8")
    results = TicketParser().parse(f)
    assert len(results) == 2
    assert "#42 Bug in login" in results[0]
    assert "bug" in results[0]
    assert "#43 Add dark mode" in results[1]
    assert "state: closed" in results[1]


def test_ticket_parser_single_issue(tmp_path: Path):
    issue = {"number": 1, "title": "Hello", "body": "World", "state": "open", "labels": []}
    f = tmp_path / "issue.json"
    f.write_text(json.dumps(issue), encoding="utf-8")
    results = TicketParser().parse(f)
    assert len(results) == 1
    assert "#1 Hello" in results[0]


def test_ticket_parser_null_body(tmp_path: Path):
    issue = {"number": 5, "title": "No body", "body": None, "state": "open", "labels": []}
    f = tmp_path / "issue.json"
    f.write_text(json.dumps(issue), encoding="utf-8")
    results = TicketParser().parse(f)
    assert len(results) == 1
    assert "No body" in results[0]


def test_markdown_parser_sections(tmp_path: Path):
    f = tmp_path / "notes.md"
    f.write_text("# Setup\n\nInstall deps.\n\n## Docker\n\nRun container.\n", encoding="utf-8")
    results = MarkdownParser().parse(f)
    assert len(results) == 2
    assert "Setup" in results[0]
    assert "Docker" in results[1]


def test_markdown_parser_breadcrumb(tmp_path: Path):
    f = tmp_path / "docs.md"
    f.write_text("# Guide\n\n## Install\n\nRun pip install.\n", encoding="utf-8")
    results = MarkdownParser().parse(f)
    assert any("Guide > Install" in r for r in results)


def test_markdown_parser_no_headings(tmp_path: Path):
    f = tmp_path / "plain.md"
    f.write_text("Just some plain text.\nNo headings here.\n", encoding="utf-8")
    results = MarkdownParser().parse(f)
    assert len(results) == 1
    assert "plain text" in results[0]


def test_markdown_parser_empty(tmp_path: Path):
    f = tmp_path / "empty.md"
    f.write_text("", encoding="utf-8")
    results = MarkdownParser().parse(f)
    assert results == []
