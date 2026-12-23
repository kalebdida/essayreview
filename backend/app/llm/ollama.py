import asyncio
import json
import time

import httpx

from ..config import get_settings
from .base import LLMResult, LLMUnavailable, finished_part, in_circles


class OllamaProvider:
    name = "ollama"

    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or get_settings().ollama_url).rstrip("/")

    async def health(self) -> dict:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                v = (await c.get(f"{self.base_url}/api/version")).json()
                tags = (await c.get(f"{self.base_url}/api/tags")).json()
                try:
                    ps = (await c.get(f"{self.base_url}/api/ps")).json().get("models", [])
                except Exception:
                    ps = []
            return {"ok": True, "version": v.get("version"), "models": [m["name"] for m in tags.get("models", [])],
                    "loaded": [{"name": m.get("name"), "size_vram": m.get("size_vram"), "size": m.get("size")} for m in ps]}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": f"Ollama is not reachable at {self.base_url}: {e.__class__.__name__}"}

    async def list_models(self) -> list[dict]:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.get(f"{self.base_url}/api/tags")
                r.raise_for_status()
                return r.json().get("models", [])
        except Exception as e:  # noqa: BLE001
            raise LLMUnavailable(f"Cannot list models from Ollama at {self.base_url}: {e}") from e

    async def pull(self, model: str) -> dict:
        async with httpx.AsyncClient(timeout=None) as c:
            r = await c.post(f"{self.base_url}/api/pull", json={"model": model, "stream": False})
            r.raise_for_status()
            return r.json()

    async def generate(self, system, user, *, model=None, json_schema=None, options=None, cancel_event=None, on_progress=None, on_text=None) -> LLMResult:
        """on_progress: optional async callback(tokens_so_far), called every ~40 streamed tokens.
        on_text: optional async callback(text_so_far), called every ~10, so finished notes can be shown early."""
        s = get_settings()
        model = model or s.llm_model
        opts = {"temperature": s.llm_temperature, "num_ctx": s.llm_num_ctx, "num_predict": s.llm_max_output_tokens}
        opts.update(options or {})
        body = {"model": model, "stream": True, "options": opts, "think": s.llm_think, "keep_alive": s.llm_keep_alive,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if json_schema:
            body["format"] = json_schema
        t0 = time.monotonic()
        parts: list[str] = []
        final: dict = {}
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(s.llm_timeout_seconds, connect=5)) as c:
                async with c.stream("POST", f"{self.base_url}/api/chat", json=body) as r:
                    if r.status_code == 404:
                        raise LLMUnavailable(f"Model '{model}' is not installed. Run: ollama pull {model}")
                    if r.status_code >= 400:
                        txt = (await r.aread()).decode(errors="ignore")[:500]
                        raise LLMUnavailable(f"Ollama error {r.status_code}: {txt}")
                    async for line in r.aiter_lines():
                        if cancel_event is not None and cancel_event.is_set():
                            raise asyncio.CancelledError("Review cancelled")
                        if not line:
                            continue
                        chunk = json.loads(line)
                        if "error" in chunk:
                            raise LLMUnavailable(f"Ollama: {chunk['error']}")
                        parts.append(chunk.get("message", {}).get("content", ""))
                        if on_progress is not None and len(parts) % 40 == 0:
                            await on_progress(len(parts))
                        if on_text is not None and len(parts) % 10 == 0:
                            await on_text("".join(parts))
                        if chunk.get("done"):
                            final = chunk
                        elif json_schema and len(parts) % 40 == 0 and in_circles("".join(parts)):
                            final = {"done_reason": "stuck"}
                            break  # hanging up stops the model
        except httpx.ConnectError as e:
            raise LLMUnavailable(f"Ollama is not running at {self.base_url}. Start it with `ollama serve`.") from e
        except httpx.TimeoutException as e:
            raise LLMUnavailable(f"The local model timed out after {s.llm_timeout_seconds}s. Try a smaller model or shorter essay.") from e
        except httpx.TransportError as e:  # Ollama was stopped or crashed mid-answer
            raise LLMUnavailable("The local model stopped while it was answering. Please try again.") from e
        text = "".join(parts)
        if final.get("done_reason") == "stuck":
            text = json.dumps(finished_part(text), ensure_ascii=False)
        return LLMResult(text=text, model=model, prompt_tokens=final.get("prompt_eval_count"),
                         output_tokens=final.get("eval_count"), duration_ms=int((time.monotonic() - t0) * 1000), raw={k: v for k, v in final.items() if k != "message"})

    async def embed(self, texts, *, model=None):
        model = model or get_settings().embedding_model
        try:
            async with httpx.AsyncClient(timeout=300) as c:
                r = await c.post(f"{self.base_url}/api/embed", json={"model": model, "input": texts, "keep_alive": get_settings().llm_keep_alive})
                if r.status_code == 404:
                    raise LLMUnavailable(f"Embedding model '{model}' is not installed. Run: ollama pull {model}")
                r.raise_for_status()
                return r.json()["embeddings"]
        except httpx.ConnectError as e:
            raise LLMUnavailable(f"Ollama is not running at {self.base_url}.") from e
