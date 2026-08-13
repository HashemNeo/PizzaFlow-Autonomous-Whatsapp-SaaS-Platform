"""Application configuration settings for the Pizza Flow backend."""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Ollama
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_DEFAULT_MODEL: str = "qwen3:8b"
    OLLAMA_EMBEDDING_MODEL: str = "qwen3-embedding:0.6b"
    OLLAMA_TIMEOUT_SECONDS: float = 600.0

    # Qdrant
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_API_KEY: Optional[str] = None
    QDRANT_VECTOR_SIZE: int = 1024
    QDRANT_DISTANCE: str = "Cosine"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_EMBEDDING_CACHE_TTL: int = 86400  # 24 hours

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./pizza_flow.db"

    # VRAM / context management
    VRAM_TOTAL_GB: float = 16.0
    VRAM_SAFE_THRESHOLD_GB: float = 11.5
    KV_CACHE_MB_PER_TOKEN: float = 0.075
    DEFAULT_CONTEXT_TOKENS: int = 8192
    MAX_CONTEXT_TOKENS: int = 32768
    CONTEXT_EXPANSION_TRIGGER_TURNS: int = 20
    CONTEXT_EXPANDED_TOKENS: int = 16384

    # Model VRAM footprints (GB)
    MODEL_VRAM_GB: dict[str, float] = {
        "qwen3:8b": 5.2,
        "qwen2.5:3b": 2.1,
        "qwen3-embedding:0.6b": 0.4,
        "expert:conversation": 1.2,
        "expert:order": 1.2,
        "expert:recommendation": 1.2,
        "expert:complaint": 1.2,
    }

    # Ingestion
    EMBEDDING_BATCH_SIZE: int = 16


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()