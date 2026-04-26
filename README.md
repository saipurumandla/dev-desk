# dev-desk

AI-powered developer knowledge and ops copilot. Indexes PDFs, logs, GitHub
Issues, and markdown notes into a local vector store and answers natural-language
queries with cited sources.

## Architecture

```
frontend (Next.js 14 App Router)
    └── chat UI · project switcher · analytics dashboard · history drawer

backend (FastAPI + Python 3.12)
    ├── ingest/     loader · cleaner · chunker · parsers (log/ticket/md) · hash tracker
    ├── embed/      sentence-transformers all-mpnet-base-v2
    ├── store/      ChromaDB PersistentClient · SQLite project + job + history tables
    ├── retrieve/   hybrid BM25+vector RRF · cross-encoder reranker · metadata filters · LRU cache
    ├── llm/        OpenAI gpt-4o-mini · streaming SSE
    ├── jobs/       asyncio.Queue worker · BackgroundTasks ingestion
    ├── eval/       faithfulness + context precision heuristics
    ├── history/    query history store
    └── analytics/  per-project volume + latency + top sources
```

## Quick start

```bash
# backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# frontend
cd frontend
npm install
npm run dev
```

### Upgrading from chromadb 0.4

New chromadb cant read the old store. Run this once, it moves the old folder to
`chroma_data-0.4-backup`, re-embeds every chunk into a new store and checks the counts:

```bash
cd backend
python -m app.store.migrate
```

Delete the backup folder when search works again.

## API

| Method | Path | Description |
|--------|------|-------------|
| POST | /retrieve | Semantic search, returns top-k chunks (cached) |
| POST | /retrieve/stream | Streaming SSE answer from the configured LLM |
| POST | /projects | Create project |
| GET  | /projects | List projects |
| POST | /projects/{id}/ingest | Upload file (async job) |
| GET  | /projects/jobs/{id} | Poll ingestion job status |
| GET  | /analytics/{project_id} | Query volume, latency, top sources |

## Environment

Copy `.env.example` to `.env`. By default answers come from a local Ollama:

```bash
ollama pull qwen3.6:27b   # about 17 GB, fits one 24 GB GPU
```

Search and upload work without it. For OpenAI set `LLM_PROVIDER=openai` and
`OPENAI_API_KEY`.

## Requirements

Python 3.13 · Node 24 · See `backend/requirements.txt` and `frontend/package.json`

## License

MIT, see [LICENSE](LICENSE).
