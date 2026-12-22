"""An open-weight model run by a hosting company through the OpenAI-compatible API most of them offer (DeepInfra by default).

Used only when the owner sets MARGIN_LLM_PROVIDER=hosted: MARGIN never changes from a local model to this one by itself.
Every call goes through the monthly budget first. Essays are sent to the company for the review and are never logged here."""
import asyncio
import json
import time

import httpx

from ..config import get_settings
from . import budget
from .base import LLMResult, LLMUnavailable

RETRY_WAITS = (1.0, 3.0)  # a busy or restarting service, before any text has arrived
TEXT_EVERY = 0.35  # seconds between previews; each one is checked in full, which costs processor time


def _tokens(chars: int) -> int:
    return chars // 3 + 8  # on the safe side: English is closer to 4 characters per token


def _refusal(status: int, body: str) -> LLMUnavailable | None:
    """What went wrong, in words a student can read; None if trying again may help. The company's own text goes to nobody: it can quote the request."""
    if status in (401, 403):
        return LLMUnavailable("The AI service refused MARGIN's key. The administrator needs to check it.")
    if status == 402 or "balance" in body.lower():
        return LLMUnavailable("Reviews are paused: MARGIN's account with the AI service has run out of credit.")
    if status == 429 or status >= 500:
        return None
    return LLMUnavailable(f"The AI service could not handle this request (error {status}). Please try again later.")


class HostedProvider:
    name = "hosted"

    def __init__(self):
        s = get_settings()
        self.base_url = s.hosted_url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {s.hosted_api_key}"}
        self._listed: tuple[float, list[dict]] = (0.0, [])

    async def _models(self) -> list[dict]:
        at, rows = self._listed
        if not rows or time.monotonic() - at > 600:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.get(f"{self.base_url}/models", headers=self.headers)
                r.raise_for_status()
                rows = r.json()["data"]
            self._listed = (time.monotonic(), rows)
        return rows

    def price(self, model: str) -> tuple[float, float]:
        """Dollars per token, in and out: our own setting, or the company's current list price if that is higher."""
        s = get_settings()
        listed = next((((m.get("metadata") or {}).get("pricing") or {}) for m in self._listed[1] if m.get("id") == model), {})
        ask = lambda k, ours: max(ours, float(listed.get(k) or 0)) / 1e6  # noqa: E731
        return ask("input_tokens", s.hosted_price_in), ask("output_tokens", s.hosted_price_out)

    async def health(self) -> dict:
        s = get_settings()
        out = {"ok": False, "label": s.hosted_name, "version": "", "loaded": [], "budget": budget.status()}
        if not s.hosted_api_key:
            return out | {"error": f"No key is set for {s.hosted_name} (MARGIN_HOSTED_API_KEY)."}
        try:
            models = [m["id"] for m in await self._models()]
        except Exception as e:  # noqa: BLE001
            return out | {"error": f"{s.hosted_name} can't be reached right now ({type(e).__name__})."}
        if out["budget"]["used_up"]:
            return out | {"models": models, "error": budget.paused_message()}
        return out | {"ok": True, "models": models}

    async def list_models(self) -> list[dict]:
        from .registry import HOSTED_CATALOG
        try:
            have = {m["id"] for m in await self._models()}
        except Exception as e:  # noqa: BLE001
            raise LLMUnavailable(f"The model list can't be read right now ({type(e).__name__}).") from e
        return [{"name": m["name"], "size": 0, "details": {}} for m in HOSTED_CATALOG if m["name"] in have]

    async def pull(self, model: str) -> dict:
        raise LLMUnavailable("Hosted models don't need downloading.")

    async def generate(self, system, user, *, model=None, json_schema=None, options=None, cancel_event=None, on_progress=None, on_text=None) -> LLMResult:
        s, opts = get_settings(), options or {}
        model = model or s.hosted_model
        most = int(opts.get("num_predict", s.llm_max_output_tokens))
        body = {"model": model, "stream": True, "stream_options": {"include_usage": True}, "max_tokens": most, "temperature": opts.get("temperature", s.llm_temperature),
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], **s.hosted_extra}
        if json_schema:
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": json_schema}}
        p_in, p_out = self.price(model)
        guess_in = _tokens(len(system) + len(user) + len(json.dumps(json_schema or "")))
        held = guess_in * p_in + most * p_out
        booked = await asyncio.to_thread(budget.reserve, held)
        t0 = time.monotonic()
        parts, usage, why, sent = [], {}, None, False
        try:
            for wait in (*RETRY_WAITS, None):
                try:
                    async with httpx.AsyncClient(timeout=httpx.Timeout(s.hosted_timeout_seconds, connect=10)) as c:
                        async with c.stream("POST", f"{self.base_url}/chat/completions", json=body, headers=self.headers) as r:
                            if r.status_code >= 400:
                                refused = _refusal(r.status_code, (await r.aread()).decode(errors="ignore"))
                                if refused:
                                    raise refused
                                raise httpx.TransportError(f"status {r.status_code}")
                            sent = True
                            first, last_text = None, 0.0
                            async for line in r.aiter_lines():
                                if cancel_event is not None and cancel_event.is_set():
                                    raise asyncio.CancelledError("Review cancelled")
                                if not line.startswith("data:") or line.strip() == "data: [DONE]":
                                    continue
                                chunk = json.loads(line[5:])
                                usage = chunk.get("usage") or usage
                                if chunk.get("error"):
                                    raise httpx.TransportError("the service stopped mid-answer")
                                for ch in chunk.get("choices") or []:
                                    why = ch.get("finish_reason") or why
                                    piece = (ch.get("delta") or {}).get("content") or ""
                                    if not piece:
                                        continue
                                    first = first or time.monotonic()
                                    parts.append(piece)
                                    if on_progress is not None and len(parts) % 40 == 0:
                                        await on_progress(len(parts))
                                    if on_text is not None and time.monotonic() - last_text >= TEXT_EVERY:
                                        await on_text("".join(parts))
                                        last_text = time.monotonic()
                    break
                except httpx.TransportError as e:
                    if parts or wait is None:
                        raise LLMUnavailable("The AI service is busy or stopped while it was answering. Please try again in a minute.") from e
                    await asyncio.sleep(wait)
        finally:
            text = "".join(parts)
            i, o = usage.get("prompt_tokens") or (guess_in if sent else 0), usage.get("completion_tokens") or (_tokens(len(text)) if text else 0)
            cost = max(float(usage.get("estimated_cost") or 0), i * p_in + o * p_out)
            await asyncio.shield(asyncio.to_thread(budget.settle, booked, held, cost, i, o))
        done = time.monotonic()
        raw = {"done_reason": why, "cost_usd": cost}
        if first:
            raw |= {"prompt_eval_duration": (first - t0) * 1e9, "eval_duration": max(1e-3, done - first) * 1e9}
        return LLMResult(text=text, model=model, prompt_tokens=i, output_tokens=o, duration_ms=int((done - t0) * 1000), raw=raw)

    async def embed(self, texts, *, model=None):
        return await asyncio.to_thread(embed_hosted, texts, model)


def embed_hosted(texts: list[str], model: str | None = None) -> list[list[float]]:
    """Meaning vectors for library search. Small and cheap (about a cent for twenty books), but still counted."""
    s = get_settings()
    out: list[list[float]] = []
    with httpx.Client(timeout=60, headers={"Authorization": f"Bearer {s.hosted_api_key}"}) as c:
        for n in range(0, len(texts), 64):
            batch = texts[n:n + 64]
            held = sum(_tokens(len(t)) for t in batch) * s.hosted_price_embed / 1e6
            booked, i = budget.reserve(held), 0
            try:
                for wait in (*RETRY_WAITS, None):
                    try:
                        r = c.post(f"{s.hosted_url.rstrip('/')}/embeddings", json={"model": model or s.hosted_embedding_model, "input": batch, "encoding_format": "float"})
                        if r.status_code >= 400:
                            refused = _refusal(r.status_code, r.text)
                            if refused:
                                raise refused
                            raise httpx.TransportError(f"status {r.status_code}")
                        break
                    except httpx.TransportError as e:
                        if wait is None:
                            raise LLMUnavailable(f"The embedding model didn't answer ({type(e).__name__}).") from e
                        time.sleep(wait)
                d = r.json()
                i = (d.get("usage") or {}).get("prompt_tokens") or sum(_tokens(len(t)) for t in batch)
                out += [row["embedding"] for row in sorted(d["data"], key=lambda row: row["index"])]
            finally:
                budget.settle(booked, held, i * s.hosted_price_embed / 1e6, i)
    return out
