import os
import sys
from pathlib import Path

import pytest

from app.ingest import pdf_parser
from app.ingest.doc_chunker import chunk_document
from app.ingest.pdf_parser import OcrWorker, parse_pdf

PDFS = Path(__file__).parent / "fixtures" / "pdf"
NAMES = ["scanned", "table", "twocol"]


async def nothing(_):
    return None


@pytest.fixture
def replay(monkeypatch):
    monkeypatch.setattr(pdf_parser, "WORKER", Path(__file__).parent / "fixtures" / "fake_ocr_worker.py")
    monkeypatch.setattr("app.config.settings.ocr_python", sys.executable)
    monkeypatch.setattr("app.config.settings.pdf_parser", "auto")
    monkeypatch.setenv("FAKE_OCR", "replay")
    monkeypatch.setattr(pdf_parser, "ocr", OcrWorker())


@pytest.mark.parametrize("name", NAMES)
async def test_recorded_ocr_matches_snapshot(replay, name):
    parsed = await parse_pdf(PDFS / f"{name}.pdf", nothing)
    await pdf_parser.ocr.stop()
    assert parsed.engine == "paddleocr-vl"
    assert parsed.pages == [(PDFS / "ocr" / f"{name}.expected.md").read_text()]


async def test_snapshots_chunk_into_sections(replay):
    sections = {}
    for name in NAMES:
        parsed = await parse_pdf(PDFS / f"{name}.pdf", nothing)
        sections[name] = [(c.page, c.metadata.get("section", "")) for c in chunk_document(parsed.pages, source=f"{name}.pdf")]
    await pdf_parser.ocr.stop()
    assert sections["scanned"] == [(1, "RUNBOOK: Rotate the API keys")]
    table = chunk_document([(PDFS / "ocr" / "table.expected.md").read_text()], source="table.pdf")
    [codes] = [c for c in table if "| PL-1004 |" in c.text]
    assert codes.metadata["section"].endswith("1. Charge errors") and codes.text.count("| PL-") == 4
    # known model mistake, see fixtures/pdf/README.md
    assert ("Incident Review: Card Charge Timeouts > Fixes") in [s for _, s in sections["twocol"]]
    follow = chunk_document([(PDFS / "ocr" / "twocol.expected.md").read_text()], source="twocol.pdf")[-1]
    assert follow.metadata["section"].endswith("Follow up") and "exponential backoff" in follow.text


@pytest.mark.gpu
@pytest.mark.skipif(not os.environ.get("OCR_PYTHON"), reason="needs OCR_PYTHON, a venv with paddleocr and a GPU")
@pytest.mark.parametrize("name,must", [("scanned", "every 90 days"), ("table", "| PL-2002 |"), ("twocol", "## Timeline")])
async def test_real_ocr(monkeypatch, name, must):
    monkeypatch.setattr("app.config.settings.ocr_python", os.environ["OCR_PYTHON"])
    monkeypatch.setattr("app.config.settings.ocr_server_url", os.environ.get("OCR_SERVER_URL", ""))
    monkeypatch.setattr("app.config.settings.ocr_device", os.environ.get("OCR_DEVICE", "gpu"))
    monkeypatch.setattr(pdf_parser, "ocr", OcrWorker())
    parsed = await parse_pdf(PDFS / f"{name}.pdf", nothing)
    await pdf_parser.ocr.stop()
    assert parsed.engine == "paddleocr-vl" and must in parsed.pages[0]
