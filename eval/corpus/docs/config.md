# Configuration reference

All settings come from environment variables or the .env file.

| Setting | Default | Meaning |
|---|---|---|
| CHUNK_SIZE | 512 | words per chunk for plain text |
| CHUNK_OVERLAP | 64 | words shared between chunks |
| EMBED_MODEL | all-mpnet-base-v2 | sentence-transformers model |
| LLM_PROVIDER | ollama | ollama or openai |
| OLLAMA_MODEL | qwen3.6:27b | local answer model |
| DOC_MAX_CONTEXT | 16384 | tokens for asking a whole document |
| RATE_LIMIT_REQUESTS | 60 | requests per window per client |

Changing EMBED_MODEL needs a full re-embed, see the rebuild runbook.
