# Changelog

## v10.0.0 (December 2026)

Security updates, and the docker setup works again.

- next 16.2.4 to 16.4.6: the Next.js advisories from May to October (middleware bypass,
  cache poisoning, image optimizer SSRF and RCE), sharp 0.35.5 and postcss 8.5.23 with it
- Frontend dev tools updated for their advisories (vite, vitest, undici, js-yaml,
  brace-expansion, nanoid, zod and others), cross-spawn and minimatch in December
- Backend: pypdf 6.21.4 (many slow or memory heavy PDF cases), python-multipart 0.0.34,
  pydantic-settings 2.16.3, sentence-transformers 5.7.0, filelock 4.6.1
- Docker: images on Node 24 and Python 3.13 (the frontend image did not build since
  Next 16), CPU torch, git in the backend image, `.dockerignore` keeps `.env` files out
- Docker: compose defaults to the local Ollama model, clones, MCP tokens and the model
  cache go to the data volume (uploads and git syncs failed with permission denied)
- Incident windows take times with `Z` or an offset, bad windows answer 422 instead of an
  empty list or a 500
- Answer check for local models (`eval/answer_check.py`); qwen3.8:27b was not better
  than qwen3.6:27b here, so the default stays
- MCP: `incident_reports` and `get_incident_report`, read-only, scope `incidents`
- Phones: the side pane opens from a button in the top bar, tabs show only icons, so
  chat and incidents get the full width (before, the pane took 240 of 390 px)
- Not fixed yet: chromadb advisories for its server mode (DevDesk uses the embedded
  store) and orjson advisories from December, neither has a fixed release

## v9.0.0 — November 2026

Incident desk, and search judged by numbers.

- Log volume per service and level in 5 minute buckets, from connector syncs
- Spike detection with a rolling z-score, rules per service
- Incidents tab: spikes, commits and new issues in one time ordered table, with log lines
- Drafted incident summary with citations from the local model, edited before saving
- Retrieval eval: 47 labelled questions, recall@k and MRR, report in eval/REPORT.md
- Search is now vector + BM25 over every chunk, fused with RRF (MRR 0.671 to 0.759),
  then reranked by a cross-encoder (to 0.857); both chosen from the eval
- Read-only MCP server over stdio and HTTP with per project, per scope tokens

## v8.0.0 — August 2026

Code and big documents. Most questions are really "where in our code is this", and big
PDFs used to come out as broken text.

- Git repo connector: clone and pull over https or a local path, index only what changed,
  never run repo code
- Code cut per function and class with tree-sitter (Python, TypeScript, Go); path, symbol,
  lines and commit kept with each part
- Answers cite code as `path:line`, the file opens with line numbers and context
- Commits indexed and linked to issues by `fixes #12`; "Related" shows them under an issue
- Find symbol: exact names first, then similar code
- PDFs read with PaddleOCR-VL-1.6 into markdown with tables, page progress on upload;
  pypdf stays as the fallback and says when it was used
- Documents and notes cut at headings, tables kept whole, citations with page and section
- Ask the whole document, read in parts when it does not fit the context
- Tests on a fixture repo and on snapshots of a real OCR run

## v7.0.0 — May 2026

New look and a local first stack. Answers read like a document, every claim points to
its source.

- Editor style interface: slate theme with light mode, file tabs, folder sidebar,
  status bar, IBM Plex type. Rules in DESIGN.md, enforced by lint and a CSS test
- Answers render as markdown with code blocks and inline `[n]` citations that open
  the source excerpt in a side pane
- Upload many files at once; logs, GitHub issues and notes keep their source type
- Connectors as a table with live sync output and an archive view
- Activity tab: question history, answer time, grounding, most used sources
- Local Ollama with qwen3.6 by default, search works without a model
- Python 3.13, chromadb 1.x with a migration script, Next 16, React 19, Tailwind 4
- Fixes: connector dedupe across projects, stable keys for logs without a cursor,
  line breaks kept in stored chunks, sync times shown in the right time zone
- CI for backend tests and frontend lint, types, tests and build

## v6.0.0 — March 2026

Live source connectors.

- GitHub issues connector, fetching incrementally over the REST API
- HTTP log connector for any JSON endpoint, with an optional cursor field
- Scheduler polling due connectors every minute
- Archive sweeper retiring old connector chunks, with restore by id
- Connector page, sync progress over SSE, archive drawer

## v5.2.0 — January 2026

- Job tracking moved into a shared context, global upload toasts
- JSON uploads and correct file names through the ingest pipeline

## v5.1.0 — December 2025

Production hardening.

- API key middleware, per client rate limiting, request ids in logs
- Readiness endpoint checking the store, database and LLM
- Job recovery on startup, Ollama as a provider
- Session login with a server side API proxy, several users
- Docker images and compose stack, rotating JSON logs

## v5.0.0 — December 2025

Production platform. Retrieval quality measured, history stored, analytics dashboarded.

- Heuristic evaluator scoring faithfulness and context precision
- Query history SQLite store with per-project timeline
- Analytics endpoint: volume, latency, top sources
- Analytics dashboard (Recharts) + query history drawer (Framer Motion Sheet)
- structlog replaces stdlib logging throughout

## v4.0.0 — August 2025

Async pipelines and streaming.

- Async ingestion job queue via FastAPI BackgroundTasks + asyncio.Queue
- Incremental indexing: SHA-256 content hash, skip unchanged files
- In-memory LRU query cache with 5-minute TTL
- Streaming SSE answer endpoint (OpenAI stream=True)
- StreamingAnswerPanel with blinking cursor + ingestion progress ring

## v3.0.0 — April 2025

Hybrid retrieval quality. Python upgraded to 3.12.

- BM25 keyword index (rank-bm25 BM25Okapi)
- Hybrid retrieval: RRF fusion (k=60) combining vector + BM25
- MetadataFilter: time range, service, level, source_type validation
- Cross-encoder reranker (ms-marco-MiniLM-L-6-v2), top-20 → top-5
- FilterBuilder, RelevanceBar, RankBadge, DebugView, CommandPalette (cmdk)

## v2.0.0 — January 2025

Multi-source ingestion.

- Log parser (structured + plain), ticket parser (GitHub Issues JSON), markdown parser
- Unified SourceType discriminated union across all record types
- Source-aware retrieval filtering via ChromaDB where clause
- RecordTypeTabs (layoutId), SourceFilterBar, CitationBadge

## v1.0.0 — October 2024

Document RAG MVP.

- OpenAI gpt-4o-mini answer generation with inline citations
- Project model: named ChromaDB collections via SQLite registry
- Next.js 14 App Router frontend: chat interface, upload, project switcher
- CitationList stagger animation, SourcePreview panel

## v0.1.0 — June 2024

Project foundation.

- FastAPI skeleton with lifespan, Pydantic v2 settings
- PDF + text loader (pypdf), text cleaner, sliding-window chunker
- sentence-transformers all-mpnet-base-v2 local embeddings
- ChromaDB PersistentClient vector store
- POST /retrieve returning top-k chunks with similarity scores
