import pytest
from app.ingest.chunker import chunk_text, Chunk
from app.ingest.cleaner import clean_text


def test_basic_chunking():
    text = " ".join(["word"] * 600)
    chunks = chunk_text(text, source="test.txt", chunk_size=512, overlap=64)
    assert len(chunks) > 1
    for c in chunks:
        assert isinstance(c, Chunk)
        assert c.source == "test.txt"
        assert c.id


def test_chunk_ids_are_unique():
    text = " ".join(["word"] * 600)
    chunks = chunk_text(text, source="doc.txt")
    ids = [c.id for c in chunks]
    assert len(ids) == len(set(ids))


def test_short_text_single_chunk():
    chunks = chunk_text("hello world", source="short.txt")
    assert len(chunks) == 1
    assert chunks[0].text == "hello world"


def test_empty_text_returns_empty():
    chunks = chunk_text("", source="empty.txt")
    assert chunks == []


def test_invalid_chunk_size_too_small():
    with pytest.raises(ValueError, match="chunk_size"):
        chunk_text("text", source="f.txt", chunk_size=50)


def test_invalid_chunk_size_too_large():
    with pytest.raises(ValueError, match="chunk_size"):
        chunk_text("text", source="f.txt", chunk_size=3000)


def test_invalid_overlap_equals_chunk_size():
    with pytest.raises(ValueError, match="overlap"):
        chunk_text("text", source="f.txt", chunk_size=512, overlap=512)


def test_chunk_idx_sequential():
    text = " ".join(["word"] * 1200)
    chunks = chunk_text(text, source="doc.txt", chunk_size=512, overlap=64)
    for i, c in enumerate(chunks):
        assert c.chunk_idx == i


def test_overlap_creates_continuity():
    text = " ".join([f"w{i}" for i in range(600)])
    chunks = chunk_text(text, source="f.txt", chunk_size=200, overlap=50)
    # last words of chunk N should appear in first words of chunk N+1
    if len(chunks) > 1:
        tail = set(chunks[0].text.split()[-50:])
        head = set(chunks[1].text.split()[:50])
        assert tail & head


def test_clean_then_chunk():
    raw = "hello\r\nworld   extra   spaces\n\n\n\nnew para"
    cleaned = clean_text(raw)
    chunks = chunk_text(cleaned, source="doc.txt", chunk_size=100)
    assert len(chunks) >= 1


def test_line_breaks_survive_chunking():
    text = '{"level": "ERROR", "msg": "db timeout"}\n{"level": "INFO", "msg": "retry ok"}\n\n#12 Login fails\nstate: open'
    [c] = chunk_text(text, source="api.log", chunk_size=100, overlap=10)
    assert c.text == text


def test_line_breaks_do_not_change_sizes_or_ids():
    words = [f"w{i}" for i in range(250)]
    flat = chunk_text(" ".join(words), source="s", chunk_size=100, overlap=20)
    lined = chunk_text("\n".join(words), source="s", chunk_size=100, overlap=20)
    assert [c.id for c in flat] == [c.id for c in lined]
    assert [c.text.split() for c in flat] == [c.text.split() for c in lined]
    assert lined[1].text.startswith("w80\nw81")


def test_code_chunks_keep_exact_lines():
    from app.ingest.chunker import chunk_lines
    code = "\n".join(f"    line_{i} = {i}" for i in range(1, 131)) + "\n\n"
    chunks = chunk_lines(code, source="app/x.py", max_lines=60, overlap=10)
    assert [(c.metadata["start_line"], c.metadata["end_line"]) for c in chunks] == [("1", "60"), ("51", "110"), ("101", "130")]
    assert chunks[0].text.splitlines()[0] == "    line_1 = 1"
    assert chunks[-1].text.endswith("    line_130 = 130")
