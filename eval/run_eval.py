"""Retrieval eval: labelled questions over a fixed corpus, no LLM judge.

Run from the repo root with the backend venv:
    python eval/run_eval.py            # writes eval/REPORT.md and eval/results.json
"""
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "backend"))

from app.embed.embedder import embed_query, embed_texts  # noqa: E402
from app.ingest.chunker import chunk_text  # noqa: E402
from app.ingest.cleaner import clean_text  # noqa: E402
from app.ingest.code_chunker import chunk_code  # noqa: E402
from app.ingest.doc_chunker import chunk_document  # noqa: E402
from app.ingest.upload_router import parse_upload  # noqa: E402
from app.models.chunk import Chunk  # noqa: E402
from app.retrieve.bm25_index import build_index, tokenize  # noqa: E402

CORPUS = ROOT / "corpus"
K = (1, 3, 5, 10)
RRF_K = 60


def load_corpus() -> list[Chunk]:
    # same parsers and chunkers as an upload or a git sync
    chunks: list[Chunk] = []
    for path in sorted(p for p in CORPUS.rglob("*") if p.is_file()):
        rel = str(path.relative_to(CORPUS))
        if rel.startswith("code/"):
            chunks += chunk_code(path.read_text(), source=rel, path=rel)
        elif path.suffix == ".md":
            chunks += chunk_document([path.read_text()], source=rel, numbered=False)
        else:
            _, text = parse_upload(path, path.name)
            chunks += chunk_text(clean_text(text), source=rel, chunk_size=512, overlap=64)
    return chunks


def relevant(q: dict, chunks: list[Chunk]) -> set[int]:
    return {i for i, c in enumerate(chunks) if c.source == q["source"] and q["must"] in c.text}


def fuse(*rankings: list[int]) -> list[int]:
    score: dict[int, float] = {}
    for ranking in rankings:
        for r, i in enumerate(ranking):
            score[i] = score.get(i, 0.0) + 1 / (RRF_K + r)
    return sorted(score, key=score.get, reverse=True)


class Searcher:
    def __init__(self, chunks: list[Chunk]):
        self.vectors = np.array(embed_texts([c.text for c in chunks]), dtype=np.float32)
        self.vectors /= np.linalg.norm(self.vectors, axis=1, keepdims=True)
        self.bm25 = build_index(chunks)
        self.chunks = chunks

    def vector(self, q: str, n: int) -> list[int]:
        v = np.array(embed_query(q), dtype=np.float32)
        return list(np.argsort(-(self.vectors @ (v / np.linalg.norm(v))))[:n])

    def keyword(self, q: str, n: int, among: list[int] | None = None) -> list[int]:
        scores = self.bm25.get_scores(tokenize(q))
        pool = among if among is not None else range(len(self.chunks))
        ranked = sorted(pool, key=lambda i: scores[i], reverse=True)
        return [i for i in ranked if scores[i] > 0][:n]

    def modes(self):
        return {
            "keyword (BM25, all chunks)": lambda q: self.keyword(q, 10),
            "vector (what /retrieve did)": lambda q: self.vector(q, 10),
            "hybrid, old (BM25 inside vector top 20)": lambda q: fuse(v := self.vector(q, 20), self.keyword(q, 20, among=v))[:10],
            "hybrid (vector 50 + BM25 50, RRF)": lambda q: fuse(self.vector(q, 50), self.keyword(q, 50))[:10],
            "live /retrieve on chroma (default settings)": self.live,
            "hybrid + rerank top 20 (ms-marco-MiniLM-L-6)": lambda q: self.reranked(q, "cross-encoder/ms-marco-MiniLM-L-6-v2"),
            "hybrid + rerank top 20 (bge-reranker-v2-m3)": lambda q: self.reranked(q, "BAAI/bge-reranker-v2-m3"),
        }

    def reranked(self, q: str, model: str) -> list[int]:
        from app.retrieve.reranker import _get_encoder
        top = fuse(self.vector(q, 50), self.keyword(q, 50))[:20]
        scores = _get_encoder(model).predict([(q, self.chunks[i].text) for i in top])
        return [i for _, i in sorted(zip(scores, top), key=lambda x: -x[0])][:10]

    def live(self, q: str) -> list[int]:
        # the real app code on a real store
        from app.retrieve.retriever import retrieve
        index = {(c.source, c.chunk_idx): i for i, c in enumerate(self.chunks)}
        return [index[(c.source, c.chunk_idx)] for c in retrieve(q, self.store, top_k=10)]

    def load_store(self, path: Path) -> None:
        from app.config import settings
        from app.store import vector_store
        settings.chroma_path = path
        vector_store._client = None
        self.store = "eval"
        vector_store.upsert_chunks(self.store, self.chunks, self.vectors.tolist())


def score(ranked: list[int], good: set[int]) -> dict:
    first = next((r for r, i in enumerate(ranked) if i in good), None)
    return {**{f"recall@{k}": float(first is not None and first < k) for k in K},
            "mrr@10": 0.0 if first is None else 1 / (first + 1)}


def kind(q: str) -> str:
    # one or two words: someone pasted a name
    return "exact" if len(q.split()) <= 2 else "natural"


def run(modes: dict | None = None) -> dict:
    questions = json.loads((ROOT / "questions.json").read_text())
    chunks = load_corpus()
    unlabelled = [q["q"] for q in questions if not relevant(q, chunks)]
    if unlabelled:
        raise SystemExit(f"no chunk matches these labels: {unlabelled}")
    searcher = Searcher(chunks)
    with tempfile.TemporaryDirectory() as tmp:
        searcher.load_store(Path(tmp))
        return _score_all(questions, chunks, searcher, modes)


def _score_all(questions, chunks, searcher, modes):
    results = {}
    modes = modes or searcher.modes()
    for search in modes.values():
        search("warm up")  # model loading is not query time
    for name, search in modes.items():
        rows, spent = [], 0.0
        for q in questions:
            t = time.perf_counter()
            ranked = search(q["q"])
            spent += time.perf_counter() - t
            rows.append({"q": q["q"], "kind": kind(q["q"]), **score(ranked, relevant(q, chunks))})
        results[name] = {"rows": rows, "ms_per_query": round(spent * 1000 / len(questions), 1)}
    return {"questions": len(questions), "chunks": len(chunks), "modes": results}


def mean(rows: list[dict], key: str, k: str | None = None) -> float:
    picked = [r[key] for r in rows if k is None or r["kind"] == k]
    return sum(picked) / len(picked) if picked else 0.0


def report(res: dict) -> str:
    lines = [
        "# Retrieval eval",
        "",
        f"{res['questions']} labelled questions over {res['chunks']} chunks from `eval/corpus`. A hit is a chunk from",
        "the labelled file that holds the labelled phrase. No LLM judges anything. Run `python eval/run_eval.py`.",
        "",
        "| Mode | recall@1 | recall@3 | recall@5 | recall@10 | MRR@10 | exact names, recall@5 | plain questions, recall@5 | ms/query |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for name, m in res["modes"].items():
        rows = m["rows"]
        cells = [f"{mean(rows, f'recall@{k}'):.3f}" for k in K] + [f"{mean(rows, 'mrr@10'):.3f}",
                 f"{mean(rows, 'recall@5', 'exact'):.3f}", f"{mean(rows, 'recall@5', 'natural'):.3f}", f"{m['ms_per_query']}"]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    res = run()
    (ROOT / "results.json").write_text(json.dumps(res, indent=1))
    print(report(res))
