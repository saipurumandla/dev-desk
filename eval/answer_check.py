"""Answer check for the local model: same questions, same retrieval, no LLM judge.

Needs a running Ollama with the model pulled:
    OLLAMA_MODEL=qwen3.8:27b python eval/answer_check.py

A question counts as answered when its labelled fact ("must") is in the answer, and as
cited right when one of its [n] points at a part that holds that fact.
"""
import json
import re
import sys
import time

from run_eval import ROOT, Searcher, load_corpus, relevant

from app.config import settings  # noqa: E402
from app.llm.client import _extra, get_client  # noqa: E402
from app.llm.generator import _MAX_CONTEXT_CHUNKS, _build_messages  # noqa: E402

TOP = 5


def ask(question: str, context: list) -> tuple[str, float]:
    t = time.perf_counter()
    resp = get_client().chat.completions.create(model=settings.ollama_model, temperature=0.2,
                                                messages=_build_messages(question, context), **_extra())
    return resp.choices[0].message.content or "", time.perf_counter() - t


def check(q: dict, answer: str, context: list, good: set[int], ids: list[int]) -> dict:
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", answer)}
    return {"q": q["q"], "answered": q["must"].lower() in answer.lower(),
            "cited_right": any(ids[n - 1] in good for n in cited if 0 < n <= len(context)),
            "bad_cites": len([n for n in cited if not 0 < n <= len(context)])}


def main() -> None:
    questions = json.loads((ROOT / "questions.json").read_text())
    chunks = load_corpus()
    searcher = Searcher(chunks)
    rows, spent = [], 0.0
    ask("warm up", [])  # loading the model is not answer time
    for q in questions:
        ids = searcher.reranked(q["q"], settings.reranker)[:min(TOP, _MAX_CONTEXT_CHUNKS)]
        context = [chunks[i] for i in ids]
        answer, took = ask(q["q"], context)
        spent += took
        rows.append({**check(q, answer, context, relevant(q, chunks), ids), "seconds": round(took, 1)})
    n = len(rows)
    total = {"model": settings.ollama_model, "questions": n,
             "answered": round(sum(r["answered"] for r in rows) / n, 3),
             "cited_right": round(sum(r["cited_right"] for r in rows) / n, 3),
             "bad_cites": sum(r["bad_cites"] for r in rows), "s_per_answer": round(spent / n, 1)}
    print(json.dumps(total))
    out = ROOT / "answers.json"
    saved = json.loads(out.read_text()) if out.exists() else {}
    saved[settings.ollama_model] = {"total": total, "rows": rows}
    out.write_text(json.dumps(saved, indent=1) + "\n")


if __name__ == "__main__":
    sys.exit(main())
