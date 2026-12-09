# Retrieval eval

47 labelled questions over 48 chunks from `eval/corpus`. A hit is a chunk from
the labelled file that holds the labelled phrase. No LLM judges anything. Run `python eval/run_eval.py`.

| Mode | recall@1 | recall@3 | recall@5 | recall@10 | MRR@10 | exact names, recall@5 | plain questions, recall@5 | ms/query |
|---|---|---|---|---|---|---|---|---|
| keyword (BM25, all chunks) | 0.638 | 0.830 | 0.872 | 0.915 | 0.738 | 1.000 | 0.842 | 0.1 |
| vector (what /retrieve did) | 0.532 | 0.809 | 0.851 | 0.915 | 0.671 | 1.000 | 0.816 | 3.4 |
| hybrid, old (BM25 inside vector top 20) | 0.617 | 0.894 | 0.894 | 0.936 | 0.745 | 1.000 | 0.868 | 3.4 |
| hybrid (vector 50 + BM25 50, RRF) | 0.638 | 0.894 | 0.894 | 0.957 | 0.759 | 1.000 | 0.868 | 3.5 |
| live /retrieve on chroma (default settings) | 0.787 | 0.915 | 0.936 | 0.979 | 0.857 | 1.000 | 0.921 | 33.3 |
| hybrid + rerank top 20 (ms-marco-MiniLM-L-6) | 0.787 | 0.915 | 0.936 | 0.979 | 0.857 | 1.000 | 0.921 | 31.1 |
| hybrid + rerank top 20 (bge-reranker-v2-m3) | 0.809 | 0.979 | 0.979 | 0.979 | 0.883 | 1.000 | 0.974 | 508.1 |

## How it works

- `eval/corpus`: 19 files from one made-up billing service: runbooks, docs, two OCR'd
  PDFs, GitHub issues, a service log and code. They go through the same parsers and
  chunkers as an upload or a git sync.
- `eval/questions.json`: 47 questions. Each names the file with the answer and a phrase
  the right chunk must hold, so a hit is the right chunk, not just the right file. Short
  ones are exact names (an error code, a setting, a function); the rest are plain
  questions, many on purpose without the words of the answer.
- recall@k: share of questions with a right chunk in the top k. MRR@10: 1/rank of the
  first right chunk, 0 when it is not in the top 10.
- Embeddings are all-mpnet-base-v2, like the app. Vector search is exact cosine here.

## What it shows

- Vector search alone, which `/retrieve` used, is last on recall@1 and MRR. Exact names
  are fine at this size; plain questions miss most often.
- The old hybrid only re-ranked the vector top 20 with BM25, so a chunk that matches only
  by keyword can never come back. With 48 chunks the top 20 is 40% of the corpus, which
  hides that; a real project has thousands of chunks.
- Vector top 50 plus BM25 over every chunk, fused with RRF, is best or tied on every
  column at the same cost. `/retrieve` uses it.

## Reranker trial

A cross-encoder reads the question and each of the top 20 hybrid results together and
orders them again. Both models were timed on one RTX 3090 after loading.

- ms-marco-MiniLM-L-6: MRR 0.759 to 0.857, recall@1 0.638 to 0.787, about 30 ms a query.
- bge-reranker-v2-m3: MRR 0.883 and recall@3 0.979, but about 500 ms a query, 16 times
  slower, for 2.6 more points of MRR. On CPU it is slower still.

Decision: the MiniLM reranker is on by default (`RERANKER`, empty turns it off). The
"live" row runs the real `retrieve()` on a Chroma store with default settings and matches
the MiniLM row. bge-reranker-v2-m3 is one setting away for teams with a GPU to spare.
Qwen3-Reranker was not tried: it needs its own prompt format, not the cross-encoder API.

## Limits of this eval

- 47 questions and 48 chunks: one question is about 2 points of recall, so small
  differences between modes are noise.
- The log parser keeps only time, level and message of a JSON log line; fields like
  `service` or `model` are dropped and can not be searched.
- The labels were written by the same person who wrote the corpus.

## Answer model

`python eval/answer_check.py` asks the local model every question with the top 5 parts
from the default search (hybrid + MiniLM rerank), same prompt as the chat. A question is
answered when its labelled phrase is in the answer, and cited right when one of its [n]
points at a part that holds the phrase. Still no LLM judge. One RTX 3090, Ollama, Q4_K_M,
thinking off. Results per model in `eval/answers.json`.

| Model | answered | cited right | wrong [n] | s/answer |
|---|---|---|---|---|
| qwen3.6:27b (default) | 0.830 | 0.915 | 0 | 2.7 |
| qwen3.8:27b-q4_K_M | 0.809 | 0.915 | 0 | 4.7 |

Decision: keep qwen3.6:27b. qwen3.8 cites the same parts and misses one more phrase, and
takes 1.7 times as long per answer. One question is 2 points here, so the two are a tie
on quality; speed decides. Most misses are wording ("every 90 days" said another way),
not wrong answers. Try again when the next model is out, it is one command.
