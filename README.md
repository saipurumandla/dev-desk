# dev-desk

Developer knowledge and ops desk. Indexes docs, logs, GitHub issues and markdown notes
into a local vector store and answers questions with numbered citations back to the
exact source. Runs fully local with Ollama by default.

![Chat with an answer, inline citations and the sources pane](docs/screenshots/chat.png)

## Screens

| | |
|---|---|
| ![Upload](docs/screenshots/upload.png) | ![Connectors](docs/screenshots/connectors.png) |
| **Upload**: drop files, each is indexed as a doc, log, issue or note | **Connectors**: GitHub issues and HTTP log sources on a timer, with live sync output |
| ![Activity](docs/screenshots/activity.png) | ![Light theme](docs/screenshots/chat-light.png) |
| **Activity**: questions per day, most used sources, past answers | **Light theme**, follows the system or the toggle in the status bar |

The look is an editor (slate panes, file tabs, status bar). See [DESIGN.md](DESIGN.md).

## Architecture

```
frontend (Next.js 16, React 19, Tailwind 4)
    └── chat · upload · connectors · activity · command palette (Ctrl K)

backend (FastAPI, Python 3.13)
    ├── ingest/      parsers per file type (log, issues, markdown, pdf/text) · chunker · hash tracker
    ├── embed/       sentence-transformers all-mpnet-base-v2
    ├── store/       ChromaDB 1.x · SQLite for projects, jobs, history
    ├── retrieve/    hybrid BM25 + vector with RRF · reranker · source type filter · cache
    ├── llm/         Ollama (default) or OpenAI, streamed over SSE
    ├── connectors/  GitHub issues and HTTP logs, scheduler, live progress
    ├── archive/     moves old connector items out of search, restore by id
    ├── history/     every answered question, with time and grounding
    └── analytics/   per project volume, latency, top sources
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
| POST | /retrieve | Search, returns top-k chunks (cached) |
| POST | /retrieve/stream | Streamed answer with citations, saved to history |
| POST | /projects | Create project |
| GET  | /projects | List projects |
| POST | /projects/{id}/ingest | Upload a file (background job) |
| GET  | /projects/jobs/{id} | Ingestion job status |
| GET  | /connectors/{project_id} | List connectors |
| POST | /connectors/{project_id} | Add a GitHub issues or HTTP log connector |
| POST | /connectors/{project_id}/{id}/sync | Sync now, returns a job id |
| GET  | /connectors/{project_id}/{id}/sync/{job_id}/stream | Sync progress (SSE) |
| GET  | /archive/{project_id} | Archived chunk counts per connector |
| GET  | /history/{project_id} | Recent questions and answers |
| GET  | /analytics/{project_id} | Question volume, latency, top sources |

## Environment

Copy `.env.example` to `.env`. By default answers come from a local Ollama:

```bash
ollama pull qwen3.6:27b   # about 17 GB, fits one 24 GB GPU
```

Search and upload work without it. For OpenAI set `LLM_PROVIDER=openai` and
`OPENAI_API_KEY`.

## Development

```bash
cd backend && pytest
cd ../frontend && npm test && npm run lint && npm run typecheck
```

The lint fails on colours outside the design tokens, gradients, blur and big radius.

## Requirements

Python 3.13 · Node 24 · See `backend/requirements.txt` and `frontend/package.json`

## License

MIT, see [LICENSE](LICENSE).
