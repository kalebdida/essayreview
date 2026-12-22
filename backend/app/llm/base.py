"""What every model runtime offers. The owner picks one (MARGIN_LLM_PROVIDER); nothing here ever switches to another."""
from dataclasses import dataclass, field
from typing import Any, Protocol


class LLMUnavailable(Exception):
    """Raised when the model cannot be used. Never triggers a fallback to another provider."""


@dataclass
class LLMResult:
    text: str
    model: str
    prompt_tokens: int | None = None
    output_tokens: int | None = None
    duration_ms: int | None = None
    raw: dict[str, Any] = field(default_factory=dict)


class LLMProvider(Protocol):
    name: str

    async def health(self) -> dict: ...
    async def list_models(self) -> list[dict]: ...
    async def generate(self, system: str, user: str, *, model: str | None = None, json_schema: dict | None = None,
                       options: dict | None = None, cancel_event=None) -> LLMResult: ...
    async def embed(self, texts: list[str], *, model: str | None = None) -> list[list[float]]: ...
