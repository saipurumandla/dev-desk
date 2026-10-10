# Dev Desk Architecture Notes

## Overview

Dev Desk is a RAG (Retrieval-Augmented Generation) pipeline that indexes developer
documents, logs, and tickets into a local ChromaDB vector store and answers
natural-language queries with cited sources.

## Components

### Ingestion Pipeline

- **Loader** (`ingest/loader.py`) — reads `.pdf`, `.txt`, `.md`, `.log`, `.json`
- **Cleaner** (`ingest/cleaner.py`) — strips control characters, normalises whitespace
- **Chunker** (`ingest/chunker.py`) — sliding window, configurable `chunk_size` (default 512) and `chunk_overlap` (default 64)
- **Hash Tracker** (`ingest/hash_tracker.py`) — SHA-256 per file; skips unchanged files on re-ingest

### Embedding

Uses `sentence-transformers` with `all-mpnet-base-v2` running locally — no API key required.
Output dimension: 768.

### Vector Store

`chromadb.PersistentClient` backed by a local SQLite file at `./chroma_data`.
Each project gets its own collection named `{slug}-{uuid4[:8]}`.

### Retrieval

Hybrid pipeline:

1. **Vector search** — top-20 candidates from ChromaDB cosine similarity
2. **BM25** — keyword index built from the same 20 candidates
3. **RRF fusion** — Reciprocal Rank Fusion with k=60 merges both ranked lists
4. **Cross-encoder reranker** — `cross-encoder/ms-marco-MiniLM-L-6-v2` reorders top-20 → returns top-5

### LLM

Supports `openai` (gpt-4o-mini) and `ollama` (any local model).
Configured via `LLM_PROVIDER` env variable.
Streaming answers via SSE on `POST /retrieve/stream`.

### Storage

| Store | Technology | Purpose |
|---|---|---|
| Vector store | ChromaDB | Chunk embeddings |
| Project registry | SQLite (aiosqlite) | Project metadata |
| Job queue | SQLite + asyncio.Queue | Ingestion jobs |
| Query history | SQLite | Past queries + answers |
| Hash tracker | SQLite | File change detection |

## API Endpoints

| Method | Path | Description |
|---|---|---|
| POST | /projects | Create project |
| GET | /projects | List projects |
| POST | /projects/{id}/ingest | Upload file (async background job) |
| GET | /projects/jobs/{id} | Poll ingestion job status |
| POST | /retrieve | Hybrid search, returns top-k chunks + answer |
| POST | /retrieve/stream | Streaming SSE answer |
| GET | /analytics/{project_id} | Query volume, top sources, latency |

## Configuration

All settings come from environment variables (via `.env`).
See `.env.example` for the full list.

Key settings:

```
LLM_PROVIDER=ollama          # or openai
OLLAMA_MODEL=llama3.1:8b
CHUNK_SIZE=512
CHUNK_OVERLAP=64
TOP_K=5
API_KEY=                     # empty disables auth (dev mode)
```

## Known Limitations

- BM25 index is rebuilt in-memory per request from the ChromaDB candidates — not persisted
- No multi-tenancy: all projects share the same ChromaDB instance
- Max file size: 50 MB per upload
- Max query length: 1000 characters

## Deployment

Backend: `uvicorn app.main:app --reload`
Frontend: `npm run dev`

No Docker required for local development.
