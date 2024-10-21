import json
import pytest
from pathlib import Path
from app.ingest.log_parser import LogParser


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
    f.write_text(
        '{"level":"INFO","message":"started"}\nplain text line\n',
        encoding="utf-8",
    )
    results = LogParser().parse(f)
    assert len(results) == 2
    assert "level=INFO" in results[0]
    assert results[1] == "plain text line"
