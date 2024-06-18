import pytest
from pathlib import Path
from app.ingest.loader import load_file


def test_load_txt(tmp_path: Path):
    f = tmp_path / "sample.txt"
    f.write_text("hello world")
    assert load_file(f) == "hello world"


def test_load_md(tmp_path: Path):
    f = tmp_path / "notes.md"
    f.write_text("# heading\ncontent")
    assert "heading" in load_file(f)


def test_load_log(tmp_path: Path):
    f = tmp_path / "app.log"
    f.write_text("2024-04-08 ERROR something failed")
    assert "ERROR" in load_file(f)


def test_unsupported_extension(tmp_path: Path):
    f = tmp_path / "data.csv"
    f.write_text("a,b,c")
    with pytest.raises(ValueError, match="unsupported"):
        load_file(f)


def test_load_empty_txt(tmp_path: Path):
    f = tmp_path / "empty.txt"
    f.write_text("")
    assert load_file(f) == ""


def test_load_unicode(tmp_path: Path):
    f = tmp_path / "unicode.txt"
    f.write_text("こんにちは world", encoding="utf-8")
    assert "こんにちは" in load_file(f)
