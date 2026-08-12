import asyncio
import json
import os
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

import structlog
from pypdf import PdfReader

from app.config import settings
from app.ingest.html_tables import tables_to_markdown

log = structlog.get_logger(__name__)
WORKER = Path(__file__).with_name("ocr_worker.py")
NO_OCR = "read with pypdf: no OCR set up, tables and scanned pages may be lost"


@dataclass
class ParsedPdf:
    pages: list[str]  # markdown, one per page
    engine: str
    note: str | None = None


class OcrWorker:
    """One long running OCR process, the model loads once."""

    def __init__(self) -> None:
        self.proc: asyncio.subprocess.Process | None = None
        self.lock = asyncio.Lock()

    async def _start(self) -> asyncio.subprocess.Process:
        if self.proc and self.proc.returncode is None:
            return self.proc
        env = {**os.environ, "OCR_DEVICE": settings.ocr_device, "OCR_PIPELINE": settings.ocr_pipeline,
               "OCR_SERVER_URL": settings.ocr_server_url}
        self.proc = await asyncio.create_subprocess_exec(
            settings.ocr_python, str(WORKER), env=env, limit=64 * 1024 * 1024,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        )
        first = json.loads(await asyncio.wait_for(self.proc.stdout.readline(), settings.ocr_start_timeout) or b"{}")
        if not first.get("ready"):
            await self.stop()
            raise RuntimeError("ocr worker did not start")
        return self.proc

    async def pages(self, pdf: Path, on_page: Callable[[int], Awaitable[None]]) -> list[str]:
        async with self.lock:
            proc = await self._start()
            proc.stdin.write((json.dumps({"pdf": str(pdf)}) + "\n").encode())
            await proc.stdin.drain()
            pages: list[str] = []
            while True:
                raw = await asyncio.wait_for(proc.stdout.readline(), settings.ocr_page_timeout)
                if not raw:
                    self.proc = None
                    raise RuntimeError("ocr worker stopped")
                msg = json.loads(raw)
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                if msg.get("done"):
                    return pages
                pages.append(msg["markdown"])
                await on_page(len(pages))

    async def stop(self) -> None:
        if self.proc and self.proc.returncode is None:
            self.proc.kill()
            await self.proc.wait()
        self.proc = None


ocr = OcrWorker()


def page_count(pdf: Path) -> int:
    return len(PdfReader(str(pdf)).pages)


def _pypdf(pdf: Path) -> list[str]:
    return [p.extract_text() or "" for p in PdfReader(str(pdf)).pages]


async def parse_pdf(pdf: Path, on_page: Callable[[int], Awaitable[None]]) -> ParsedPdf:
    mode = settings.pdf_parser
    if mode == "pypdf" or (mode == "auto" and not settings.ocr_python):
        return ParsedPdf(await asyncio.to_thread(_pypdf, pdf), "pypdf", NO_OCR if mode == "auto" else None)
    try:
        pages = await ocr.pages(pdf, on_page)
        return ParsedPdf([tables_to_markdown(p) for p in pages], "paddleocr-vl")
    except Exception as exc:
        # a broken GPU or worker should not lose the upload
        log.warning("ocr failed, using pypdf", pdf=pdf.name, error=str(exc))
        await ocr.stop()
        return ParsedPdf(await asyncio.to_thread(_pypdf, pdf), "pypdf", f"OCR failed ({str(exc)[:120]}), read with pypdf")
