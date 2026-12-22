"""Central configuration. All values can be overridden by environment variables or backend/.env."""
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", env_prefix="MARGIN_", extra="ignore")

    env: str = "development"
    secret_key: str = "change-me-in-production"
    access_token_minutes: int = 60 * 24 * 7
    database_url: str = f"sqlite:///{BASE_DIR / 'data' / 'margin.db'}"
    data_dir: Path = BASE_DIR / "data"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Local inference (Ollama). Never a paid cloud API.
    llm_provider: str = "ollama"
    ollama_url: str = "http://127.0.0.1:11434"
    llm_model: str = "gemma4:e4b-it-qat"
    # One size for every call: when it changes between calls, Ollama reloads the whole model (5-60 s).
    llm_num_ctx: int = 12288
    llm_temperature: float = 0.3
    llm_max_output_tokens: int = 3072
    llm_timeout_seconds: int = 900
    llm_think: bool = False
    # How long Ollama keeps a model in memory after a request. Reloading costs 10-60 s on CPU.
    llm_keep_alive: str = "30m"

    # Embeddings (local)
    embedding_provider: str = "ollama"  # ollama | sentence-transformers
    embedding_model: str = "nomic-embed-text"
    # auto = pgvector on PostgreSQL, Chroma on SQLite. Explicit values: pgvector | chroma | numpy
    vector_backend: str = "auto"

    # Limits
    max_upload_mb: int = 100
    max_essay_words: int = 2500
    review_concurrency: int = 1
    default_review_quota: int = 30  # reviews per rolling 30 days, per user
    require_invite_code: bool = False
    rate_limit_per_minute: int = 240  # per signed-in user, or per address; a page following a review asks about 50 times a minute

    bootstrap_admin_email: str | None = None
    bootstrap_admin_password: str | None = None

    @field_validator("database_url")
    @classmethod
    def _driver(cls, v: str) -> str:
        """Managed hosts hand out postgres:// or postgresql:// URLs; SQLAlchemy needs the driver named."""
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")

    @property
    def chroma_dir(self) -> Path:
        return self.data_dir / "chroma"


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if s.env == "production" and (s.secret_key == "change-me-in-production" or len(s.secret_key) < 32):
        raise RuntimeError("Set MARGIN_SECRET_KEY to a random value of at least 32 characters in production.")
    s.data_dir.mkdir(parents=True, exist_ok=True)
    try:
        s.data_dir.chmod(0o700)
    except OSError:
        pass
    return s
