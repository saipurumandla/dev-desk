# dev-desk

Developer knowledge and ops desk. Indexes docs, big PDFs, logs, GitHub issues, notes and
git repositories into a local vector store and answers questions with numbered citations
back to the exact source: a page and section, or a file and line. Runs fully local with
Ollama by default.

![Chat with an answer, inline citations and the sources pane](docs/screenshots/chat.png)

## Screens

| | |
|---|---|
| ![Upload](docs/screenshots/upload.png) | ![Connectors](docs/screenshots/connectors.png) |
| **Upload**: drop files, each is indexed as a doc, log, issue or note | **Connectors**: GitHub issues and HTTP log sources on a timer, with live sync output |
| ![Activity](docs/screenshots/activity.png) | ![Light theme](docs/screenshots/chat-light.png) |
| **Activity**: questions per day, most used sources, past answers | **Light theme**, follows the system or the toggle in the status bar |
| ![Code answer](docs/screenshots/git-chat.png) | ![Related changes](docs/screenshots/related.png) |
| **Code**: answers point at `path:line`, the file opens with line numbers | **Related**: an issue shows the commits that fixed it and the functions they touched |
| ![Symbol search](docs/screenshots/symbols.png) | ![Whole document](docs/screenshots/whole-doc.png) |
| **Find symbol**: exact names first, then similar code | **Ask the whole document**: the full text goes to the model, answers cite pages |
| ![Incidents](docs/screenshots/incidents.png) | ![Incident draft](docs/screenshots/incident-draft.png) |
| **Incidents**: log spikes next to commits and new issues, with the log lines | **Incident summary**: a cited draft from the local model, edited before it is saved |

The look is an editor (slate panes, file tabs, status bar). See [DESIGN.md](DESIGN.md).

## Architecture

```
frontend (Next.js 16, React 19, Tailwind 4)
    └── chat · upload · connectors · incidents · activity · symbols · code view · command palette (Ctrl K)

backend (FastAPI, Python 3.13)
    ├── ingest/      parsers per file type · PDF OCR (PaddleOCR-VL) · heading chunker · tree-sitter code chunker
    ├── embed/       sentence-transformers all-mpnet-base-v2
    ├── store/       ChromaDB 1.x · SQLite for projects, jobs, history
    ├── retrieve/    vector + BM25 over every chunk, RRF, cross-encoder rerank (measured in eval/)
    ├── llm/         Ollama (default) or OpenAI, streamed over SSE · whole document answers
    ├── connectors/  GitHub issues, HTTP logs and git repos (commits linked to issues), scheduler
    ├── archive/     moves old connector items out of search, restore by id
    ├── history/     every answered question, with time and grounding
    ├── incidents/   log volume per 5 min · spike detection · timeline · drafted summaries
    ├── mcp/         read-only MCP server: search, get_chunk, incident_timeline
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

### Docker

```bash
cp .env.example .env      # then set SESSION_SECRET, DEVDESK_USERS and OLLAMA_BASE_URL
docker compose up -d --build
```

Open http://localhost:3000 and log in with a user from `DEVDESK_USERS`. Data, git clones
and the downloaded embedding models live in the `devdesk_data` volume. The backend image
uses CPU torch, search does not need a GPU.

Answers need an Ollama. For one on the host set
`OLLAMA_BASE_URL=http://host.docker.internal:11434/v1` (Ollama must listen on more than
127.0.0.1, e.g. `OLLAMA_HOST=0.0.0.0`). Or set `OLLAMA_BASE_URL=http://ollama:11434/v1`
and start the one in the stack with `docker compose --profile ollama up -d`, then
`docker compose exec ollama ollama pull qwen3.6:27b`.

### Upgrading from chromadb 0.4

New chromadb cant read the old store. Run this once, it moves the old folder to
`chroma_data-0.4-backup`, re-embeds every chunk into a new store and checks the counts:

```bash
cd backend
python -m app.store.migrate
```

Delete the backup folder when search works again.

## Code: git repositories

Add a **Git repository** connector with an `https://` url or a path on the server. DevDesk
clones it into `REPOS_PATH` and on each sync reads only what changed since the last commit
it indexed. Deleted files leave search. Nothing in the repo is run: git runs without hooks
and only text files up to 512 KB are read.

- Python, TypeScript and Go are cut per function and class with tree-sitter, other
  languages in 60 line windows. Each part keeps its path, symbol, lines and commit.
- Commits are indexed too. `fixes #12` and `closes #12` link a commit to issue 12, a plain
  `#12` is a mention. Open the issue in the sources pane to see them under "Related".
- **Find symbol** in the chat sidebar: exact names, then prefix, then substring, then code
  that is about the same thing. Methods of small classes are found too.

## Big PDFs

Without setup PDFs are read with pypdf, and the upload says so: scanned pages come out
empty and tables lose their shape. With OCR set up, PaddleOCR-VL-1.6 reads every page into
markdown, tables included, and the upload shows "page 3 of 40".

OCR runs in its own venv, so the backend stays small:

```bash
python3.13 -m venv ~/ocr-venv
~/ocr-venv/bin/pip install paddlepaddle-gpu==3.3.1 -i https://www.paddlepaddle.org.cn/packages/stable/cu126/
~/ocr-venv/bin/pip install -r backend/requirements-ocr.txt
```

Set `OCR_PYTHON=~/ocr-venv/bin/python`. The model inside paddle is slow, a page can take
minutes. Serve it with vllm instead (a second venv, `paddleocr install_genai_server_deps
vllm`, then):

```bash
CUDA_VISIBLE_DEVICES=1 paddlex_genai_server --model_name PaddleOCR-VL-1.6-0.9B \
  --backend vllm --host 127.0.0.1 --port 8118
```

and set `OCR_SERVER_URL=http://127.0.0.1:8118/v1`. On one RTX 3090 the three test PDFs
take 11 seconds together. If OCR fails, the file is read with pypdf and the upload says why.

PDFs and markdown notes are cut at headings, tables stay whole, and every part keeps its
page and section. Open a document in the sources pane and pick **Ask the whole document**:
if it fits `DOC_MAX_CONTEXT` the full text goes to the model, a bigger one is read in parts
and the notes are put together. Answers cite pages like (p. 12). Documents never go to a
cloud model unless you set `LLM_PROVIDER=openai`.

## Incidents

Log entries from HTTP log connectors are counted per service and level in 5 minute
buckets. A bucket is a spike when it is far above the hour before it (z-score against a
rolling mean, with a floor so quiet services do not page on 3 lines). Change the window,
z and minimum count per service with `PUT /incidents/{project}/rules/{service}`.

The **Incidents** tab shows spikes, commits from git connectors and new GitHub issues in
one table, in time order. Times are UTC; the API also takes times with an offset
(`2026-09-05T10:00+02:00`) and answers 422 when the window is not valid. Open a spike to read its log lines. **Draft a summary** has the
local model write a cited summary from those rows only; nothing is saved until you edit
and save it. DevDesk never pages anyone and never rolls anything back.

## Search quality

`eval/` holds 47 labelled questions over a fixed corpus and a script that scores
retrieval modes with recall@k and MRR, no LLM judge (`python eval/run_eval.py`). From
`eval/REPORT.md`:

| Search | recall@1 | MRR@10 | ms/query |
|---|---|---|---|
| vector only (before) | 0.532 | 0.671 | 3 |
| vector + BM25, RRF | 0.638 | 0.759 | 4 |
| + MiniLM reranker (default) | 0.787 | 0.857 | 33 |
| + bge-reranker-v2-m3 | 0.809 | 0.883 | 508 |

Set `RERANKER=BAAI/bge-reranker-v2-m3` for the bigger model, or `RERANKER=` to turn it off.

`python eval/answer_check.py` checks the answer model the same way: is the labelled fact
in the answer, and does a citation point at the right part. qwen3.6:27b answered 0.830
at 2.7 s, qwen3.8:27b 0.809 at 4.7 s, so the default stays qwen3.6:27b.

## MCP server (read-only)

Let an editor's assistant search DevDesk. Tools: `list_projects`, `search`, `get_chunk`,
`incident_timeline`, `incident_reports`, `get_incident_report`. There are no write tools. Each token names the projects and scopes
(`search`, `incidents`) it may use; only a hash of it is stored, in `mcp_tokens.json`.

```bash
cd backend
python -m app.mcp new-token --name my-editor --projects <project id> --scopes search,incidents
python -m app.mcp http --port 8790        # or: MCP_TOKEN=<token> python -m app.mcp stdio
```

VS Code (`.vscode/mcp.json`):

```json
{ "servers": { "devdesk": { "type": "http", "url": "http://127.0.0.1:8790/mcp",
  "headers": { "Authorization": "Bearer <token>" } } } }
```

Cursor (`~/.cursor/mcp.json`):

```json
{ "mcpServers": { "devdesk": { "url": "http://127.0.0.1:8790/mcp",
  "headers": { "Authorization": "Bearer <token>" } } } }
```

The MCP server asks the DevDesk API for everything, so the backend must be running.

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
| POST | /connectors/{project_id} | Add a GitHub issues, HTTP log or git repo connector |
| POST | /connectors/{project_id}/{id}/sync | Sync now, returns a job id |
| GET  | /connectors/{project_id}/{id}/sync/{job_id}/stream | Sync progress (SSE) |
| GET  | /archive/{project_id} | Archived chunk counts per connector |
| GET  | /history/{project_id} | Recent questions and answers |
| GET  | /symbols/{project_id}?q= | Find functions and classes, exact names first |
| GET  | /code/{project_id}/{connector_id}?path=&start=&end= | Lines of a file in a synced repo |
| GET  | /related/{project_id}/issues/{number} | Commits linked to an issue and what they touched |
| GET  | /documents/{project_id}?source= | The parts of one document, in order |
| POST | /documents/{project_id}/ask | Answer from a whole document (SSE) |
| GET  | /incidents/{project_id}/timeline?start=&end= | Spikes, commits and new issues in a window |
| GET  | /incidents/{project_id}/logs?service=&level=&start=&end= | Log lines behind a spike |
| POST | /incidents/{project_id}/draft | Drafted summary of a window (SSE) |
| GET/POST/PUT | /incidents/{project_id}/reports | Saved incident reports |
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
cd backend && pytest            # OCR stubbed; pytest -m gpu runs the real one
cd ../frontend && npm test && npm run lint && npm run typecheck
```

The lint fails on colours outside the design tokens, gradients, blur and big radius.

## Requirements

Python 3.13 · Node 24 · See `backend/requirements.txt` and `frontend/package.json`

## License

MIT, see [LICENSE](LICENSE).
