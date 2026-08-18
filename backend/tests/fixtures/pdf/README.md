Fixture PDFs for the PDF parser.

- `table.pdf`: a vendor error code table, text layer
- `twocol.pdf`: an incident review in two columns, text layer
- `scanned.pdf`: a runbook page as an image only, no text layer

`ocr/*.raw.md` is what PaddleOCR-VL-1.6 wrote for each one (one page each), from a
real run: paddleocr 3.7.0, the model served by vllm on one RTX 3090, all three PDFs
in 11 seconds. `ocr/*.expected.md` is the same after `tables_to_markdown`.

Things the real run got wrong, kept on purpose so the tests show them:

- `twocol.pdf`: "retried" is read as "retired"
- `twocol.pdf`: the "Fixes" heading sits at a column break; the model puts it right
  before "Follow up", so the fixes text ends up under "Follow up"

pypdf reads nothing from `scanned.pdf`, that is why OCR is there.

Run the real OCR test with a GPU:

    OCR_PYTHON=/path/to/ocr-venv/bin/python OCR_SERVER_URL=http://127.0.0.1:8118/v1 \
      pytest -m gpu tests/test_pdf_snapshots.py
