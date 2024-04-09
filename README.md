# dev-desk

Retrieval pipeline for developer documents. Chunks and embeds PDFs and text
files into a local ChromaDB vector store, then returns top-k relevant chunks
for a natural-language query.

## Usage

    uvicorn app.main:app --reload

POST /retrieve  {"query": "...", "top_k": 5}

## Requirements

Python 3.11
See requirements.txt

## License

MIT, see [LICENSE](LICENSE).
