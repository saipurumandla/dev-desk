# Changelog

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
