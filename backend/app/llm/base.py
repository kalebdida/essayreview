"""What every model runtime offers. The owner picks one (MARGIN_LLM_PROVIDER); nothing here ever switches to another."""
import json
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


def in_circles(text: str) -> bool:
    """The model writes the same thing again and again, and would do so up to its limit: what stands at the end came three times just before that."""
    end = text[-3200:]
    before = end.rfind(end[-60:], 0, len(end) - 1)
    every = len(end) - 60 - before  # so many characters later it begins anew
    seen = max(3 * every, 240)
    return before >= 0 and seen + every <= len(end) and end[-seen:] == end[-seen - every:-every]


def finished_part(raw: str) -> dict:
    """The complete entries of a JSON object that is still being written. An entry half-way through is left out."""
    stack: list[str] = []
    in_string = escaped = False
    cut, closing = 0, ""
    for i, ch in enumerate(raw):
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
        elif ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]":
            if not stack or stack.pop() != ch:
                return {}
            if len(stack) <= 2:  # a whole note, or a whole section, just ended
                cut, closing = i + 1, "".join(reversed(stack))
    if not cut:
        return {}
    try:
        data = json.loads(raw[:cut] + closing)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}
