"""Central configuration. All values can be overridden by environment variables or backend/.env."""
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote, urlparse

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

# Companies MARGIN knows the settings of (MARGIN_HOSTED_SERVICE). Prices are in dollars per million tokens.
HOSTED_SERVICES = {
    # Free up to 10,000 "neurons" a day, which are worth $0.11 at its own prices; after that it refuses for a while (llm/budget.py). No bank card.
    # The model thinks before it answers unless told not to, which would use up the day's allowance several times faster.
    "cloudflare": {
        "hosted_name": "Cloudflare", "hosted_url": "https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1",
        "hosted_model": "@cf/google/gemma-4-26b-a4b-it", "hosted_embedding_model": "@cf/baai/bge-m3",
        "hosted_price_in": 0.10, "hosted_price_out": 0.30, "hosted_price_embed": 0.012, "ai_daily_budget_usd": 0.11,
        "hosted_extra": {"chat_template_kwargs": {"enable_thinking": False}},
    },
    "deepinfra": {
        "hosted_name": "DeepInfra", "hosted_url": "https://api.deepinfra.com/v1/openai",
        "hosted_model": "google/gemma-4-26B-A4B-it", "hosted_embedding_model": "BAAI/bge-m3",
        "hosted_price_in": 0.07, "hosted_price_out": 0.34, "hosted_price_embed": 0.01,
    },
}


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

    # Hosted model. Used only with MARGIN_LLM_PROVIDER=hosted. "cloudflare" and "deepinfra" fill in what isn't set below;
    # any other OpenAI-compatible service works too when its address, model, name and prices are given.
    hosted_service: str = "cloudflare"
    hosted_api_key: str = ""
    cloudflare_account_id: str = ""  # takes the place of {account} in the address
    hosted_url: str = ""
    hosted_name: str = ""
    hosted_model: str = ""
    hosted_embedding_model: str = ""
    hosted_extra: dict = {}  # extra fields for every request, as JSON
    hosted_timeout_seconds: int = 120  # longest silence, not the longest review
    hosted_concurrency: int = 8  # reviews at the same time, unless an administrator sets a number
    # Dollars per million tokens. The company's listed price is used when it is higher.
    hosted_price_in: float = 0.10
    hosted_price_out: float = 0.40
    hosted_price_embed: float = 0.02
    ai_monthly_budget_usd: float = 5.0  # hard stop: a call that could pass this isn't made
    ai_daily_budget_usd: float = 0.0  # the same for any 24 hours; 0 = none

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
    second_looks_per_day: int = 40  # small questions about one passage, per user: each costs about a tenth of a review
    coach_per_day: int = 40  # questions asked back while somebody writes with the guide or a lesson, per user: each costs about a tenth of a review
    questions_per_day: int = 30  # to the library, per user: each costs about a third of a review
    require_invite_code: bool = False
    # SHA-256 (hex) of a random token that may load a library file before anyone has signed up. Empty: off. Clear it once the library is in.
    library_token_sha256: str = ""
    setup_code: str = ""  # on a public address: nobody can sign up until the owner has, with this code (/register?setup=CODE)
    rate_limit_per_minute: int = 240  # per signed-in user, or per address; a page that follows a review asks about 20 times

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

    @field_validator("cloudflare_account_id", mode="before")
    @classmethod
    def _account(cls, v):
        """32 letters and digits. It is also part of every address in Cloudflare's dashboard, so a pasted link works as well."""
        found = re.search(r"(?<![0-9a-f])[0-9a-f]{32}(?![0-9a-f])", str(v or "").lower())
        return found.group() if found else ""

    @model_validator(mode="after")
    def _service(self):
        given = set(self.model_fields_set)
        if "hosted_url" in given and "hosted_service" not in given:  # an address of its own: nothing is known about that company
            self.hosted_service = "other"
        for k, v in HOSTED_SERVICES.get(self.hosted_service, {}).items():
            if k not in given:
                setattr(self, k, v)
        self.hosted_name = self.hosted_name or urlparse(self.hosted_url).hostname or self.hosted_service
        return self

    @property
    def hosted_base(self) -> str:
        return self.hosted_url.replace("{account}", self.cloudflare_account_id).rstrip("/")

    @property
    def hosted_problem(self) -> str:
        """What still has to be set before the hosted model can be used. Empty when nothing is missing."""
        if not self.hosted_api_key:
            return f"No key is set for {self.hosted_name} (MARGIN_HOSTED_API_KEY)."
        if "{account}" in self.hosted_url and not self.cloudflare_account_id:
            return "Cloudflare's account ID is missing (MARGIN_CLOUDFLARE_ACCOUNT_ID). It is 32 letters and digits."
        if not (self.hosted_url and self.hosted_model):
            return f"MARGIN doesn't know the service '{self.hosted_service}'. Set MARGIN_HOSTED_URL and MARGIN_HOSTED_MODEL."
        return ""

    @property
    def free_daily_allowance(self) -> bool:
        """The limit for 24 hours is a free allowance of the service: it refuses by itself and can't send a bill."""
        return "ai_daily_budget_usd" in HOSTED_SERVICES.get(self.hosted_service, {})

    @property
    def ai_to_connect(self) -> bool:
        """The site is online, but its hosted model has no key or address yet."""
        return self.hosted and bool(self.hosted_problem)

    @model_validator(mode="after")
    def _password(self):
        if self.database_password and self.is_postgres:
            scheme, _, rest = self.database_url.partition("://")
            who, at, where = rest.rpartition("@")
            if at:
                self.database_url = f"{scheme}://{who.partition(':')[0]}:{quote(self.database_password, safe='')}@{where}"
        if self.is_postgres and self.storage_name == "Supabase" and "sslmode=" not in self.database_url:  # never send essays unencrypted
            self.database_url += ("&" if "?" in self.database_url else "?") + "sslmode=require"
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
    def library_share(self) -> tuple[int, int, int, int]:
        """Passages and characters of each, lessons and characters of each, given to the model with every essay."""
        few = (2, 700, 5, 400) if not self.hosted else (10, 2400, 10, 700)
        return self.review_passages or few[0], few[1], self.review_lessons or few[2], few[3]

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
