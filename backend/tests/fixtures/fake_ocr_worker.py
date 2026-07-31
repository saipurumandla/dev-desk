# fake ocr_worker.py for tests, no paddle needed
import json
import os
import sys

mode = os.environ.get("FAKE_OCR", "ok")
if mode == "no-start":
    sys.exit(1)
print(json.dumps({"ready": True}), flush=True)
for line in sys.stdin:
    name = os.path.basename(json.loads(line)["pdf"])
    if mode == "error":
        print(json.dumps({"error": "CUDA out of memory"}), flush=True)
        continue
    if mode == "crash":
        sys.exit(3)
    for i in (1, 2):
        print(json.dumps({"page": i, "markdown": f"## {name} page {i}\n\n| code | retry |\n|---|---|\n| PL-1004 | yes |"}), flush=True)
    print(json.dumps({"done": True}), flush=True)
