# Runbook: rebuild the search index

When search returns nothing for a project that has files, the vector store collection is
probably missing or empty.

1. Stop the backend.
2. Move `chroma_data` aside, do not delete it.
3. Start the backend and run `python -m app.store.migrate` to re-embed every chunk.
4. Compare chunk counts with the old store; the migration prints both.
