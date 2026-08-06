import sys
from pathlib import Path

import pytest

from app.ingest import pdf_parser
from app.ingest.pdf_parser import NO_OCR, OcrWorker, parse_pdf

PDFS = Path(__file__).parent / "fixtures" / "pdf"
FAKE = Path(__file__).parent / "fixtures" / "fake_ocr_worker.py"


@pytest.fixture
def fake_ocr(monkeypatch):
    monkeypatch.setattr(pdf_parser, "WORKER", FAKE)
    monkeypatch.setattr("app.config.settings.ocr_python", sys.executable)
    monkeypatch.setattr("app.config.settings.pdf_parser", "auto")
    monkeypatch.setattr(pdf_parser, "ocr", OcrWorker())
    return monkeypatch


async def collect(pdf):
    seen = []

    async def on_page(n):
        seen.append(n)

    return await parse_pdf(pdf, on_page), seen


async def test_without_ocr_pypdf_reads_text_and_says_so(monkeypatch):
    monkeypatch.setattr("app.config.settings.ocr_python", "")
    monkeypatch.setattr("app.config.settings.pdf_parser", "auto")
    parsed, _ = await collect(PDFS / "twocol.pdf")
    assert parsed.engine == "pypdf" and parsed.note == NO_OCR
    assert "Card Charge Timeouts" in parsed.pages[0]
    scanned, _ = await collect(PDFS / "scanned.pdf")
    assert scanned.pages == [""]  # why OCR is needed


async def test_pypdf_on_purpose_has_no_note(monkeypatch):
    monkeypatch.setattr("app.config.settings.pdf_parser", "pypdf")
    monkeypatch.setattr("app.config.settings.ocr_python", sys.executable)
    parsed, _ = await collect(PDFS / "table.pdf")
    assert parsed.engine == "pypdf" and parsed.note is None


async def test_ocr_pages_come_in_order_with_progress(fake_ocr):
    parsed, seen = await collect(PDFS / "table.pdf")
    assert parsed.engine == "paddleocr-vl" and parsed.note is None
    assert parsed.pages[0].startswith("## table.pdf page 1") and "| PL-1004 | yes |" in parsed.pages[1]
    assert seen == [1, 2]
    pid = pdf_parser.ocr.proc.pid
    await collect(PDFS / "twocol.pdf")
    # the model loads once, the same process serves the next pdf
    assert pdf_parser.ocr.proc.pid == pid
    await pdf_parser.ocr.stop()


@pytest.mark.parametrize("mode,said", [("error", "CUDA out of memory"), ("crash", "ocr worker stopped"), ("no-start", "")])
async def test_ocr_trouble_falls_back_to_pypdf(fake_ocr, mode, said):
    fake_ocr.setenv("FAKE_OCR", mode)
    parsed, _ = await collect(PDFS / "twocol.pdf")
    assert parsed.engine == "pypdf" and parsed.note.startswith("OCR failed")
    assert said in parsed.note
    assert "Card Charge Timeouts" in parsed.pages[0]
    assert pdf_parser.ocr.proc is None


async def test_job_shows_page_progress_and_note(tmp_path, monkeypatch):
    from app.jobs import worker
    from app.jobs.store import create_job, get_job, init_jobs_db
    monkeypatch.setattr("app.config.settings.db_path", tmp_path / "t.db")
    monkeypatch.setattr("app.config.settings.ocr_python", "")
    await init_jobs_db()
    job = await create_job("p1")
    text = "\n".join(await worker._read_pdf(job.id, PDFS / "table.pdf"))
    got = await get_job(job.id)
    assert (got.pages_done, got.pages_total, got.note) == (1, 1, NO_OCR)
    assert "PL-2002" in text
