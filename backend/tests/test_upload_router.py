import json

import pytest

from app.ingest.upload_router import parse_upload


@pytest.mark.parametrize("name,content,kind,expect", [
    ("api.log", '{"level": "ERROR", "message": "db timeout"}\n\nplain line\n', "log", "db timeout"),
    ("issues.json", json.dumps([{"number": 7, "title": "Health check 429", "labels": ["bug"], "body": "rate limit"}]), "ticket", "labels: bug"),
    ("api-issues.json", json.dumps({"number": 8, "title": "Crash", "labels": [{"name": "p1"}]}), "ticket", "labels: p1"),
    ("settings.json", json.dumps({"retries": 3, "timeout": 5}), "document", "retries"),
    ("runbook.md", "# Restart\n\nrun the script\n\n## Rollback\n\nundo it\n", "note", "Rollback"),
    ("notes.txt", "just text", "document", "just text"),
])
def test_picks_parser_by_file_type(tmp_path, name, content, kind, expect):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    source_type, text = parse_upload(path, name)
    assert source_type == kind
    assert expect in text


def test_broken_json_is_a_document(tmp_path):
    path = tmp_path / "half.json"
    path.write_text('{"title": ', encoding="utf-8")
    assert parse_upload(path, "half.json")[0] == "document"
