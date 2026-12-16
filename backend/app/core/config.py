from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Aurora Chat"
    app_env: str = "development"
    debug: bool = False

    api_v1_prefix: str = "/api/v1"
    frontend_origin: str = "http://localhost:3000"

    # Database
    database_url: str = "postgresql+asyncpg://aurora:aurora@localhost:5433/aurora_chat"
    database_echo: bool = False

    # Credential encryption (Fernet key). Required for credential persistence.
    credential_encryption_key: str | None = None

    # Embedding config (local sentence-transformers model; no API calls for embeddings).
    default_embedding_provider: str | None = "local"
    default_embedding_model: str | None = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimensions: int = Field(default=384, ge=1)
    hf_token: str | None = None

    # Optional server-side Tavily fallback (dev convenience). Runtime-configured key takes precedence.
    tavily_api_key: str | None = None
    tavily_timeout: int = 30

    chat_context_max_messages: int = Field(default=20, ge=2, le=100)

    # Memory retrieval
    memory_top_k: int = Field(default=5, ge=1, le=20)
    memory_similarity_threshold: float = Field(default=0.45, ge=0.0, le=1.0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


settings = Settings()
