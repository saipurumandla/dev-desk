from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    chroma_path: Path = Path("./chroma_data")
    db_path: Path = Path("./devdesk.db")
    repos_path: Path = Path("./repos")      # clones for git connectors
    embed_model: str = "all-mpnet-base-v2"
    chunk_size: int = 512
    chunk_overlap: int = 64
    top_k: int = 5

    log_level: str = "INFO"
    log_file: str = ""                     # empty = stdout only
    log_max_bytes: int = 10 * 1024 * 1024
    log_backup_count: int = 5

    api_key: str = ""                      # empty = auth disabled (dev mode)
    rate_limit_requests: int = 60          # max requests per window; 0 = disabled
    rate_limit_window: int = 60            # window size in seconds

    github_token: str = ""                 # optional — 5000 req/hr vs 60 unauthenticated

    llm_provider: str = "ollama"          # "ollama" | "openai"
    openai_model: str = "gpt-4o-mini"
    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "qwen3.6:27b"
    ollama_think: bool = False             # thinking is ~5x slower, rarely worth it

    # pdf: "auto" uses OCR when ocr_python is set, else pypdf
    pdf_parser: str = "auto"               # "auto" | "paddleocr" | "pypdf"
    ocr_python: str = ""                   # python of a venv with paddleocr installed
    ocr_device: str = "gpu"                # e.g. "gpu:1" to keep GPU 0 for the LLM
    ocr_pipeline: str = "v1.6"
    ocr_server_url: str = ""               # vllm server with the OCR model, faster
    # "ask the whole document": bigger docs are read in parts
    doc_max_context: int = 16384           # tokens; 27B at 16K fits one 24 GB GPU

    # re-scores top results (eval/REPORT.md), empty = off
    reranker: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    rerank_pool: int = 20

    # read-only MCP server (python -m app.mcp)
    mcp_tokens_path: Path = Path("./mcp_tokens.json")
    mcp_backend_url: str = "http://127.0.0.1:8000"
    ocr_start_timeout: int = 600           # first start downloads the models
    ocr_page_timeout: int = 300


settings = Settings()
