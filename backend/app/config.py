"""Central configuration. All values can be overridden by environment variables or backend/.env."""
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", env_prefix="MARGIN_", extra="ignore")

    env: str = "development"
    secret_key: str = "change-me-in-production"
    access_token_minutes: int = 60 * 24 * 7
    database_url: str = f"sqlite:///{BASE_DIR / 'data' / 'margin.db'}"
    # Optional. Takes the place of the password in database_url, or of "[YOUR-PASSWORD]" as Supabase hands the address out,
    # so neither has to be edited by hand and characters like @ or # in a password can't break the address.
    database_password: str = ""
    # PostgreSQL schema for MARGIN's tables. On Supabase it is "margin" unless set: its "public" schema can be read through Supabase's own web API.
    database_schema: str = ""
    database_host_name: str = ""  # the company keeping the database, named on the privacy page; Supabase is recognised by itself
    data_dir: Path = BASE_DIR / "data"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Who runs the model: "ollama" (this machine, the default) or "hosted" (a company's servers, paid per use).
    # Only the owner can change this. MARGIN never moves from one to the other by itself.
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

    # Hosted model: any OpenAI-compatible service. Used only with MARGIN_LLM_PROVIDER=hosted.
    hosted_url: str = "https://api.deepinfra.com/v1/openai"
    hosted_name: str = "DeepInfra"
    hosted_api_key: str = ""
    hosted_model: str = "google/gemma-4-26B-A4B-it"
    hosted_embedding_model: str = "BAAI/bge-m3"
    hosted_extra: dict = {}  # extra fields for every request, as JSON
    hosted_timeout_seconds: int = 120  # longest silence, not the longest review
    hosted_concurrency: int = 8  # reviews at the same time, unless an administrator sets a number
    # Dollars per million tokens. The company's listed price is used when it is higher.
    hosted_price_in: float = 0.07
    hosted_price_out: float = 0.34
    hosted_price_embed: float = 0.01
    ai_monthly_budget_usd: float = 5.0  # hard stop: a call that could pass this isn't made

    # Embeddings
    embedding_provider: str = "auto"  # auto (follows llm_provider) | ollama | hosted | sentence-transformers
    embedding_model: str = "nomic-embed-text"
    # auto = pgvector on PostgreSQL, Chroma on SQLite. Explicit values: pgvector | chroma | numpy
    vector_backend: str = "auto"

    # Limits
    max_upload_mb: int = 100
    max_essay_words: int = 2500
    review_concurrency: int = 1
    # How much of the library goes into each review. 0 = automatic: a local model reads slowly, so it gets the best few;
    # a hosted one gets far more.
    review_passages: int = 0
    review_lessons: int = 0
    default_review_quota: int = 30  # reviews per rolling 30 days, per user
    require_invite_code: bool = False
    setup_code: str = ""  # on a public address: nobody can sign up until the owner has, with this code (/register?setup=CODE)
    rate_limit_per_minute: int = 240  # per signed-in user, or per address; a page following a review asks about 50 times a minute

    # Header in which the hosting platform puts the visitor's own address (Render: cf-connecting-ip, Northflank: x-envoy-external-address). Set it only if the platform always overwrites it.
    client_ip_header: str = ""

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

    @field_validator("database_url", "database_password", "hosted_api_key", "setup_code", mode="before")
    @classmethod
    def _pasted(cls, v):
        """These are pasted into a form. A stray space, line break or pair of quotes around them isn't part of the value."""
        v = v.strip() if isinstance(v, str) else v
        return v[1:-1].strip() if isinstance(v, str) and len(v) > 1 and v[0] == v[-1] and v[0] in "\"'" else v

    @model_validator(mode="after")
    def _password(self):
        if self.database_password and self.is_postgres:
            scheme, _, rest = self.database_url.partition("://")
            who, at, where = rest.rpartition("@")
            if at:
                self.database_url = f"{scheme}://{who.partition(':')[0]}:{quote(self.database_password, safe='')}@{where}"
        return self

    @property
    def database_problem(self) -> str:
        """What is wrong with the database address, in words for the person who pasted it. Empty when nothing is. Never repeats the address."""
        host, _, port = self.database_url.rpartition("@")[2].partition("/")[0].partition(":")
        if "[YOUR-PASSWORD]" in self.database_url:
            return "The database password is missing. Set MARGIN_DATABASE_PASSWORD to the password of the Supabase database."
        if host.startswith("db.") and host.endswith(".supabase.co"):
            return "This is Supabase's direct address, which most hosts can't reach. Use the one under Connect > Session pooler."
        if host.endswith(".pooler.supabase.com") and port == "6543":
            return "This is Supabase's transaction pooler (port 6543). MARGIN needs the one under Connect > Session pooler (port 5432)."
        return ""

    @property
    def hosted(self) -> bool:
        return self.llm_provider == "hosted"

    @property
    def embedder(self) -> tuple[str, str]:
        """Which service turns text into vectors, and with which model."""
        kind = self.embedding_provider if self.embedding_provider != "auto" else ("hosted" if self.hosted else "ollama")
        return kind, self.hosted_embedding_model if kind == "hosted" else self.embedding_model

    @property
    def library_share(self) -> tuple[int, int, int]:
        """Passages, characters of each, and lessons given to the model with every essay."""
        few = (2, 700, 5) if not self.hosted else (10, 2400, 12)
        return self.review_passages or few[0], few[1], self.review_lessons or few[2]

    @property
    def storage_name(self) -> str:
        """The company that keeps the database, for the privacy page. Empty on the site's own server."""
        host = self.database_url.partition("@")[2].partition("/")[0].partition(":")[0]
        return self.database_host_name or ("Supabase" if host.endswith((".supabase.com", ".supabase.co")) else "")

    @property
    def schema(self) -> str:
        name = self.database_schema or ("margin" if self.storage_name == "Supabase" else "")
        if name and not name.isidentifier():
            raise ValueError("MARGIN_DATABASE_SCHEMA must be a plain name.")
        return name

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
