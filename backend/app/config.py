from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    chroma_path: Path = Path("./chroma_data")
    db_path: Path = Path("./devdesk.db")
    embed_model: str = "all-mpnet-base-v2"
    chunk_size: int = 512
    chunk_overlap: int = 64
    top_k: int = 5


settings = Settings()
