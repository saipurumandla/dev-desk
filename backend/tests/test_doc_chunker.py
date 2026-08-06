from app.ingest import doc_chunker
from app.ingest.doc_chunker import chunk_document

PAGE1 = """# Paylane Gateway: Error Codes

Version 4.2 of the merchant API.

## 1. Charge errors

| Code | Meaning | Retry |
|---|---|---|
| PL-1001 | Card declined | No |
| PL-1004 | Issuer timeout | Yes |
"""
PAGE2 = """More about charges, still in section one.

## 2. Webhook errors

<table><tr><td>PL-3001</td>
<td>bad signature</td></tr></table>

Webhooks retry 5 times.
"""


def view(chunks):
    return [(c.page, c.metadata.get("section", ""), c.text.split("\n")[0]) for c in chunks]


def test_sections_follow_headings_across_pages():
    chunks = chunk_document([PAGE1, PAGE2], source="gateway.pdf")
    assert view(chunks) == [
        (1, "Paylane Gateway: Error Codes", "# Paylane Gateway: Error Codes"),
        (1, "Paylane Gateway: Error Codes > 1. Charge errors", "## 1. Charge errors"),
        (2, "Paylane Gateway: Error Codes > 2. Webhook errors", "## 2. Webhook errors"),
    ]
    # section one goes on to page 2
    assert chunks[1].metadata["page_end"] == "2"
    assert "More about charges" in chunks[1].text


def test_tables_stay_whole(monkeypatch):
    rows = "\n".join(f"| PL-{i} | meaning {i} | no |" for i in range(200))
    page = "## Codes\n\nIntro text here.\n\n| Code | Meaning | Retry |\n|---|---|---|\n" + rows + "\n\nAfter the table."
    chunks = chunk_document([page], source="big.pdf", max_words=50)
    tables = [c for c in chunks if c.text.startswith("| Code")]
    assert len(tables) == 1 and tables[0].text.count("\n") == 201
    html = chunk_document(["## Webhooks\n\n<table><tr>\n<td>a</td>\n\n<td>b</td></tr></table>"], source="h.pdf")
    assert any("<td>a</td>" in c.text and "</table>" in c.text for c in html)


def test_long_paragraph_is_cut_by_words():
    words = " ".join(f"w{i}" for i in range(120))
    chunks = chunk_document([f"## Notes\n\n{words}"], source="n.pdf", max_words=50)
    body = [c for c in chunks if c.text.startswith("w")]
    assert [len(c.text.split()) for c in body] == [50, 50, 20]
    assert all(c.metadata["section"] == "Notes" and c.page == 1 for c in body)


def test_plain_pypdf_text_and_notes_without_pages():
    chunks = chunk_document(["Just text from pypdf.\nNo headings here."], source="old.pdf")
    assert view(chunks) == [(1, "", "Just text from pypdf.")]
    note = chunk_document(["# Runbook\n\nRestart the worker."], source="runbook.md", numbered=False)
    assert note[0].page is None and note[0].metadata["section"] == "Runbook"


def test_ids_are_stable():
    a = chunk_document([PAGE1, PAGE2], source="g.pdf")
    assert [c.id for c in a] == [c.id for c in chunk_document([PAGE1, PAGE2], source="g.pdf")]
    assert doc_chunker.MAX_WORDS == 350
