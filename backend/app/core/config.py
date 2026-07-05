"""
Centralized application configuration.

All environment-dependent values are read here, once, and exposed as a
typed `settings` object. Nothing else in the codebase should call
`os.environ` directly — this is the single source of truth for config.

Database selection logic
------------------------
- If DATABASE_URL is set explicitly, it is used as-is (PostgreSQL in
  production, or any other SQLAlchemy-compatible URL).
- If DATABASE_URL is absent (or empty), the app falls back to a local
  SQLite file at ./storage/campusos_dev.db, which requires zero external
  infrastructure and works on any laptop out of the box.

The resolved URL is always available at `settings.database_url` so the
rest of the codebase never needs to know which backend is active.
"""

from __future__ import annotations

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_SQLITE_DEV_PATH = "./storage/campusos_dev.db"
_SQLITE_DEV_URL = f"sqlite:///{_SQLITE_DEV_PATH}"


class Settings(BaseSettings):
    # Database — optional here; resolved to a concrete URL by the validator.
    database_url: str = ""

    # Auth
    secret_key: str = "dev-secret-key-change-before-deploying"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # App
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    project_name: str = "CampusOS"

    # Storage
    storage_dir: str = "./storage/documents"
    max_upload_size_mb: int = 20

    # Chunking
    chunk_size_chars: int = 1200
    chunk_overlap_chars: int = 150

    # Embeddings (local sentence-transformers, no API key needed)
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_batch_size: int = 32

    # Vector store (ChromaDB, local)
    vector_store_dir: str = "./storage/vector_store"
    vector_store_collection: str = "campusos_documents"

    # RAG retrieval
    rag_top_k: int = 5
    rag_min_relevance_score: float = 0.0

    # OpenAI (answer synthesis only — embeddings are local)
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_max_tokens: int = 1024
    openai_temperature: float = 0.2

    # Pipeline
    pipeline_max_retries: int = 2

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # ------------------------------------------------------------------
    # Derived properties — never set these directly in .env
    # ------------------------------------------------------------------

    @model_validator(mode="after")
    def _resolve_database_url(self) -> "Settings":
        """
        If DATABASE_URL is absent or empty, fall back to SQLite.

        Also normalises ENVIRONMENT so callers can always compare against
        the lowercase string "development" or "production".
        """
        self.environment = self.environment.lower().strip()

        if not self.database_url:
            self.database_url = _SQLITE_DEV_URL

        return self

    # ------------------------------------------------------------------
    # Convenience helpers used by connection.py and alembic/env.py
    # ------------------------------------------------------------------

    @property
    def is_sqlite(self) -> bool:
        """True when the resolved database URL targets SQLite."""
        return self.database_url.startswith("sqlite")

    @property
    def is_postgres(self) -> bool:
        """True when the resolved database URL targets PostgreSQL."""
        return self.database_url.startswith("postgresql")


settings = Settings()
