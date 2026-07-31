# OCR worker for PDFs, runs in its own venv with paddleocr.
# pdf_parser.py starts it. stdin: {"pdf": path} per line,
# stdout: {"page": n, "markdown": ...}, then {"done": true}
import json
import os
import sys


def say(msg: dict) -> None:
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main() -> None:
    # paddle prints a lot, keep stdout for our own lines
    real_stdout = sys.stdout
    sys.stdout = sys.stderr
    from paddleocr import PaddleOCRVL

    options = {"pipeline_version": os.environ.get("OCR_PIPELINE", "v1.6"),
               "device": os.environ.get("OCR_DEVICE", "gpu")}
    if os.environ.get("OCR_SERVER_URL"):
        # the model runs in a vllm server, much faster than in paddle
        options |= {"vl_rec_backend": "vllm-server", "vl_rec_server_url": os.environ["OCR_SERVER_URL"]}
    pipeline = PaddleOCRVL(**options)
    sys.stdout = real_stdout
    say({"ready": True})
    for line in sys.stdin:
        try:
            pdf = json.loads(line)["pdf"]
            sys.stdout = sys.stderr
            for i, res in enumerate(pipeline.predict_iter(pdf), start=1):
                md = res.markdown
                text = md.get("markdown_texts", "") if isinstance(md, dict) else str(md)
                sys.stdout = real_stdout
                say({"page": i, "markdown": text})
                sys.stdout = sys.stderr
            sys.stdout = real_stdout
            say({"done": True})
        except Exception as exc:
            sys.stdout = real_stdout
            say({"error": f"{type(exc).__name__}: {exc}"[:500]})


if __name__ == "__main__":
    main()
