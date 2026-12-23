"""An open-weight model run by a hosting company through the OpenAI-compatible API most of them offer (Cloudflare by default).

Used only when the owner sets MARGIN_LLM_PROVIDER=hosted: MARGIN never changes from a local model to this one by itself.
Every call goes through the monthly and daily budget first. Essays are sent to the company for the review and are never logged here."""
import asyncio
import hashlib
import json
import logging
import re
import time
from contextlib import asynccontextmanager, suppress
from functools import lru_cache

import httpx

from ..config import get_settings
from . import budget
from .base import LLMResult, LLMUnavailable, finished_part, in_circles

log = logging.getLogger("margin.hosted")
RETRY_WAITS = (0.2, 1.0, 3.0, 8.0)  # a busy or restarting service, before any text has arrived; the second try goes to another copy of the model
TEXT_EVERY = 0.35  # seconds between previews while text comes faster than it can be read
READ_EVERY = 0.2  # seconds a stream is left alone once it has been read up to its end. Word by word, the five parts of one review would keep a small server busy all the time
SLOW_START = 2.5  # seconds without a word. Half a second is normal; now and then a request waits 20 seconds for a copy of the model that is just being started
MOST_COPIES = 3
STUCK = 40  # blanks in a row: a model held to a form sometimes wants to go on where the form ends, and then writes blanks up to its limit
EMBED_CHARS = 90_000  # per request; Cloudflare takes at most 60,000 tokens at once
# How to ask for an answer that follows a JSON schema, best first. A service that refuses one way is asked the next way, and that is remembered.
WAYS = ("stream", "whole", "words")  # schema + streaming, schema without streaming, the schema written into the instructions

NEURON_USD = 0.011 / 1000  # Cloudflare counts in "neurons": 10,000 a day are free, and this is the price of one


_certificates = lru_cache(maxsize=1)(httpx.create_ssl_context)  # reading the list of certificates takes longer than most requests, so once is enough
_open: tuple[asyncio.AbstractEventLoop, httpx.AsyncClient] | None = None


def _client(**kw) -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=httpx.Timeout(get_settings().hosted_timeout_seconds, connect=10), verify=_certificates(), **kw)


@asynccontextmanager
async def connections():
    """Held for as long as the website runs: its connections to the AI service stay open between requests, so the parts of a review can start at once."""
    global _open
    async with _client(limits=httpx.Limits(max_connections=100, max_keepalive_connections=20, keepalive_expiry=90)) as c:
        _open = asyncio.get_running_loop(), c
        try:
            yield
        finally:
            _open = None


def _at_home() -> bool:
    """In the website's own event loop. The reader in the background has its own thread and starts a new loop for every step."""
    return _open is not None and _open[0] is asyncio.get_running_loop()


@asynccontextmanager
async def _http():
    if _at_home():
        yield _open[1]
    else:
        async with _client() as c:
            yield c


def _copy_for(system: str) -> dict:
    """Requests with the same instructions go to the same copy of the model, which still remembers them: a faster start at half the price for that part.
    Other instructions go to other copies, so the parts of a report don't queue behind each other. The word is made from MARGIN's own text and says
    nothing about the student."""
    return {"x-session-affinity": "margin-" + hashlib.sha256(system.encode()).hexdigest()[:12]}


ASK_AGAIN = 300  # seconds
_said: tuple[float, bool] = (-ASK_AGAIN, False)  # when the service last answered (or was last asked), and whether it said that its free allowance is used up


class _NotLikeThis(LLMUnavailable):
    """The service refuses the form of the request, not what is in it."""


def _tokens(chars: int) -> int:
    return chars // 3 + 8  # on the safe side: English is closer to 4 characters per token


def _refusal(status: int, body: str) -> LLMUnavailable | None:
    """What went wrong, in words a student can read; None if trying again may help. The company's own text goes to nobody: it can quote the request."""
    global _said
    codes = set(re.findall(r'"(?:internal)?_?code"\s*:\s*"?(\d+)', body, re.I))
    if status == 429 and (codes & {"3036", "4006"} or "free allocation" in body.lower()):  # Cloudflare's daily allowance
        _said = (time.monotonic(), True)
        return budget.BudgetReached(budget.day_message((budget.status()["last_day"] or {}).get("back_in_hours")))
    if "5035" in codes:
        return LLMUnavailable("The AI service no longer offers this model on its free plan. The administrator needs to choose another one.")
    if status in (401, 403):
        return LLMUnavailable("The AI service refused MARGIN's key. The administrator needs to check it.")
    if status == 402 or "balance" in body.lower():
        return LLMUnavailable("Reviews are paused: MARGIN's account with the AI service has run out of credit.")
    if status in (408, 429) or status >= 500:
        return None
    return _NotLikeThis(f"The AI service could not handle this request (error {status}). Please try again later.")


def _content(message: dict) -> str:
    c = message.get("content")
    return c if isinstance(c, str) else json.dumps(c) if c else ""  # some models hand back the object itself


class HostedProvider:
    name = "hosted"

    def __init__(self):
        s = get_settings()
        self.base_url = s.hosted_base
        self.headers = {"Authorization": f"Bearer {s.hosted_api_key}"}
        self._listed: tuple[float, list[dict]] = (0.0, [])
        self._way = 0  # index in WAYS: the first one this service hasn't refused

    async def _ask_models(self) -> list[dict]:
        s = get_settings()
        async with httpx.AsyncClient(timeout=10, headers=self.headers, verify=_certificates()) as c:
            if s.hosted_service == "cloudflare":  # its OpenAI-compatible address has no list of models
                found = await asyncio.gather(*(c.get(f"{self.base_url.removesuffix('/v1')}/models/search", params={"search": m.rpartition("/")[2], "per_page": 50})
                                               for m in (s.hosted_model, s.hosted_embedding_model)))
                return [{"id": m["name"]} for r in found for m in r.raise_for_status().json()["result"]]
            r = await c.get(f"{self.base_url}/models")
            return r.raise_for_status().json()["data"]

    async def _models(self) -> list[dict]:
        at, rows = self._listed
        if not rows or time.monotonic() - at > 600:
            try:
                rows = await self._ask_models()
            except (httpx.NetworkError, httpx.RemoteProtocolError):  # one lost connection isn't an outage
                rows = await self._ask_models()
            self._listed = (time.monotonic(), rows)
        return rows

    def in_parts(self) -> bool:
        """Whether the parts of a report are written at the same time (analysis/schema.PARTS): much sooner finished, for more of the allowance."""
        return budget.plenty()

    def price(self, model: str) -> tuple[float, float]:
        """Dollars per token, in and out: our own setting, or the company's current list price if that is higher."""
        s = get_settings()
        listed = next((((m.get("metadata") or {}).get("pricing") or {}) for m in self._listed[1] if m.get("id") == model), {})
        ask = lambda k, ours: max(ours, float(listed.get(k) or 0)) / 1e6  # noqa: E731
        return ask("input_tokens", s.hosted_price_in), ask("output_tokens", s.hosted_price_out)

    async def health(self) -> dict:
        s = get_settings()
        out = {"ok": False, "label": s.hosted_name, "version": "", "loaded": [], "budget": budget.status()}
        if s.hosted_problem:
            return out | {"error": s.hosted_problem}
        try:
            models = [m["id"] for m in await self._models()]
        except httpx.HTTPStatusError as e:
            code = e.response.status_code
            if code == 429 or code >= 500:
                return out | {"error": f"{s.hosted_name} is busy right now (error {code})."}
            what = "key or the account ID" if s.hosted_service == "cloudflare" else "key"
            return out | {"error": f"{s.hosted_name} refused MARGIN's {what} (error {code}). The administrator needs to check it."}
        except Exception as e:  # noqa: BLE001
            log.warning("%s can't be reached (%s)", s.hosted_name, type(e).__name__)
            return out | {"error": f"{s.hosted_name} can't be reached right now. Please try again in a minute."}
        if why := await asyncio.to_thread(why_paused):
            return out | {"models": models, "error": why}
        return out | {"ok": True, "models": models}

    async def list_models(self) -> list[dict]:
        from .registry import hosted_catalog
        if get_settings().hosted_problem:  # nobody to ask yet
            raise LLMUnavailable(get_settings().hosted_problem)
        try:
            have = {m["id"] for m in await self._models()}
        except Exception as e:  # noqa: BLE001
            raise LLMUnavailable(f"The model list can't be read right now ({type(e).__name__}).") from e
        return [{"name": m["name"], "size": 0, "details": {}} for m in hosted_catalog() if m["name"] in have]

    async def pull(self, model: str) -> dict:
        raise LLMUnavailable("Hosted models don't need downloading.")

    def _body(self, way: str, system: str, user: str, model: str, most: int, temperature: float, schema: dict | None) -> dict:
        s = get_settings()
        if schema and way == "words":
            system += ("\n\nAnswer with one JSON object and nothing else: no introduction, no code fence. It must follow this JSON schema:\n" + json.dumps(schema))
        body = {"model": model, "temperature": temperature, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "max_completion_tokens" if s.hosted_service == "cloudflare" else "max_tokens": most, **s.hosted_extra}
        if schema and way != "words":
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": schema}}
        return body if way == "whole" else body | {"stream": True, "stream_options": {"include_usage": True}}

    async def generate(self, system, user, *, model=None, json_schema=None, options=None, cancel_event=None, on_progress=None, on_text=None) -> LLMResult:
        """When somebody is waiting for every word (`on_text`) and none has come after SLOW_START seconds, another copy of the model is asked as well.
        The one that begins first writes the answer; the others are stopped."""
        race, tries = _Race(), {}

        def ask(copy: dict):
            a = _Answer(race, cancel_event, on_progress, on_text)
            t = asyncio.ensure_future(self._answer(system, user, model, json_schema, options or {}, a, copy))
            t.add_done_callback(lambda t: (race.news.set(), t.cancelled() or t.exception()))
            tries[t] = a
        ask(_copy_for(system) if get_settings().hosted_service == "cloudflare" else {})
        try:
            while on_text is not None and WAYS[self._way] == "stream" and len(tries) < MOST_COPIES:
                with suppress(TimeoutError):
                    await asyncio.wait_for(race.news.wait(), SLOW_START)
                if race.news.is_set():
                    break
                ask({})
            left, trouble = set(tries), None
            while left:
                done, left = await asyncio.wait(left, return_when=asyncio.FIRST_COMPLETED)
                for t in done:
                    e = t.exception()  # if the review was cancelled, this line says so
                    if e is None:
                        t.result().raw["copies"] = len(tries) if len(tries) > 1 else 0
                        return t.result()
                    if race.leader is tries[t] or not isinstance(e, (_Beaten, LLMUnavailable)):
                        raise e
                    trouble = trouble or e
            raise trouble
        finally:
            for t in tries:
                t.cancel()

    async def _answer(self, system, user, model, json_schema, opts: dict, a: "_Answer", copy: dict) -> LLMResult:
        s = get_settings()
        if s.hosted_problem:
            raise LLMUnavailable("Reviews aren't switched on yet: the AI that writes them still has to be connected. Your essay is saved.")
        model = model or s.hosted_model
        most, temperature = int(opts.get("num_predict", s.llm_max_output_tokens)), opts.get("temperature", s.llm_temperature)
        p_in, p_out = self.price(model)
        guess_in = _tokens(len(system) + len(user) + len(json.dumps(json_schema or "")))
        held = guess_in * p_in + most * p_out
        booked = await (budget.reserve_together(held) if _at_home() else asyncio.to_thread(budget.reserve, held))
        try:
            for n in range(self._way if json_schema else 0, len(WAYS) if json_schema else 1):
                body = self._body(WAYS[n], system, user, model, most, temperature, json_schema)
                try:
                    await self._ask(body, a, copy)
                except _NotLikeThis:
                    if not json_schema or n + 1 == len(WAYS):
                        raise
                    log.warning("the AI service refused a request sent as '%s'; asking as '%s'", WAYS[n], WAYS[n + 1])
                    continue
                if json_schema:
                    self._way = n
                break
        finally:
            i, o, cost = a.bill(guess_in, p_in, p_out)
            await asyncio.shield(asyncio.to_thread(budget.settle, booked, held, cost, i, o))
        done = time.monotonic()
        text, raw = a.text, {"done_reason": a.why, "cost_usd": cost, "turned_away": a.turned_away}
        if a.why == "stuck":
            log.warning("the model got stuck after %d characters; keeping what was finished", len(text.rstrip()))
            text = json.dumps(finished_part(text), ensure_ascii=False)
        if a.first and a.streamed:
            raw |= {"prompt_eval_duration": (a.first - a.race.began) * 1e9, "eval_duration": max(1e-3, done - a.first) * 1e9}
        return LLMResult(text=text, model=model, prompt_tokens=i, output_tokens=o, duration_ms=int((done - a.race.began) * 1000), raw=raw)

    async def _ask(self, body: dict, a: "_Answer", copy: dict) -> None:
        global _said
        headers = self.headers | copy
        for wait in (*RETRY_WAITS, None):
            try:
                async with _http() as c:
                    a.sent = True
                    async with c.stream("POST", f"{self.base_url}/chat/completions", json=body, headers=headers) as r:
                        if r.status_code >= 400:
                            a.sent = False
                            refused = _refusal(r.status_code, (await r.aread()).decode(errors="ignore"))
                            if refused:
                                raise refused
                            a.turned_away += 1
                            raise httpx.TransportError(f"status {r.status_code}")
                        _said = (time.monotonic(), False)
                        if not body.get("stream") or "json" in r.headers.get("content-type", ""):  # one whole answer, asked for or not
                            await a.take_whole(json.loads(await r.aread()))
                        else:
                            asked = time.monotonic()
                            async for line in r.aiter_lines():
                                caught_up = time.monotonic() - asked > 0.002  # it wasn't there yet, so nothing more is waiting to be read
                                a.take_line(line)
                                if a.stuck and body.get("response_format"):
                                    a.why = "stuck"
                                    return
                                if caught_up or time.monotonic() - a.told > TEXT_EVERY:
                                    await a.tell()
                                if caught_up and not a.ended:
                                    await asyncio.sleep(READ_EVERY)
                                asked = time.monotonic()
                if not a.text and body.get("response_format"):  # accepted, but nothing came back in this form
                    raise _NotLikeThis("The AI service sent an empty answer. Please try again.")
                return
            except httpx.TransportError as e:
                a.sent = bool(a.text)
                if a.text or wait is None:
                    raise LLMUnavailable("The AI service is busy or stopped while it was answering. Please try again in a minute.") from e
                headers = self.headers  # that copy of the model may be the busy one
                await asyncio.sleep(wait)

    async def embed(self, texts, *, model=None):
        return await asyncio.to_thread(embed_hosted, texts, model)


class _Beaten(Exception):
    """Another copy of the model began first."""


class _Race:
    def __init__(self):
        self.began, self.leader = time.monotonic(), None
        self.news = asyncio.Event()  # one of them has begun, or ended without a word

    def begins(self, a: "_Answer") -> None:
        if self.leader is None:
            self.leader = a
            self.news.set()
        elif self.leader is not a:
            raise _Beaten


class _Answer:
    """What has arrived so far, and who wants to hear about it."""

    def __init__(self, race: _Race, cancel_event, on_progress, on_text):
        self.race, self.cancel_event, self.on_progress, self.on_text = race, cancel_event, on_progress, on_text
        self.parts, self.usage, self.why = [], {}, None
        self.sent = self.streamed = self.ended = False  # sent: it may cost something, even if nobody waits for it any more
        self.first, self.told, self.blanks, self.turned_away = None, 0.0, 0, 0

    @property
    def text(self) -> str:
        return "".join(self.parts)

    @property
    def stuck(self) -> bool:
        return self.blanks >= STUCK or len(self.parts) % 40 == 0 and in_circles(self.text)

    def bill(self, guess_in: int, p_in: float, p_out: float) -> tuple[int, int, float]:
        """Tokens in, tokens out, dollars."""
        if not self.sent:
            return 0, 0, 0.0
        i, o = self.usage.get("prompt_tokens") or 0, self.usage.get("completion_tokens") or 0
        if not (self.ended and i):  # cut short: until its last line Cloudflare reports each piece by itself, so what arrived is estimated, on the safe side
            i, o = max(i, guess_in), max(o, _tokens(len(self.text)) if self.text else 0)
        elif self.usage.get("neurons"):  # the company's own count, with the discount for instructions it still remembered
            return i, o, float(self.usage["neurons"]) * NEURON_USD
        return i, o, max(float(self.usage.get("estimated_cost") or 0), i * p_in + o * p_out)

    def _check_cancelled(self):
        if self.cancel_event is not None and self.cancel_event.is_set():
            raise asyncio.CancelledError("Review cancelled")

    async def take_whole(self, answer: dict) -> None:
        self.race.begins(self)
        answer = answer.get("result") or answer  # Cloudflare's own form wraps it once more
        self.usage, self.ended = answer.get("usage") or {}, True
        for ch in (answer.get("choices") or [])[:1]:
            self.why = ch.get("finish_reason")
            self.parts.append(_content(ch.get("message") or {}))
        self._check_cancelled()

    async def tell(self) -> None:
        """Pass on what has arrived so far."""
        self.told = time.monotonic()
        if self.on_progress is not None and self.parts:
            await self.on_progress(len(self.parts))
        if self.on_text is not None and self.parts:
            text = self.text
            await self.on_text(text[max(0, text.find("{")):])  # without a code fence, if there is one

    def take_line(self, line: str) -> None:
        self._check_cancelled()
        if not line.startswith("data:"):
            return
        if line.strip() == "data: [DONE]":
            self.ended = True
            return
        chunk = json.loads(line[5:])
        self.usage = chunk.get("usage") or self.usage
        if chunk.get("error") or chunk.get("errors"):
            raise httpx.TransportError("the service stopped mid-answer")
        for ch in chunk.get("choices") or []:
            self.why = ch.get("finish_reason") or self.why
            piece = _content(ch.get("delta") or {})
            if not piece:
                continue
            self.race.begins(self)
            self.first, self.streamed = self.first or time.monotonic(), True
            self.parts.append(piece)
            self.blanks = self.blanks + len(piece) if piece.isspace() else len(piece) - len(piece.rstrip())


def _batches(texts: list[str]):
    batch, size = [], 0
    for t in texts:
        if batch and (len(batch) == 64 or size + len(t) > EMBED_CHARS):
            yield batch
            batch, size = [], 0
        batch.append(t)
        size += len(t)
    if batch:
        yield batch


def embed_hosted(texts: list[str], model: str | None = None, patient: bool = True) -> list[list[float]]:
    """Meaning vectors for library search. Small and cheap (about a cent for twenty books), but still counted."""
    global _said
    s = get_settings()
    if s.hosted_problem:
        raise LLMUnavailable(s.hosted_problem)
    out: list[list[float]] = []
    with httpx.Client(timeout=60 if patient else 8, headers={"Authorization": f"Bearer {s.hosted_api_key}"}, verify=_certificates()) as c:
        for batch in _batches(texts):
            held = sum(_tokens(len(t)) for t in batch) * s.hosted_price_embed / 1e6
            booked, i, cost = budget.reserve(held), 0, 0.0
            try:
                for wait in (*RETRY_WAITS, None) if patient else (None,):
                    try:
                        r = c.post(f"{s.hosted_base}/embeddings", json={"model": model or s.hosted_embedding_model, "input": batch})
                        if r.status_code >= 400:
                            refused = _refusal(r.status_code, r.text)
                            if refused:
                                raise refused
                            raise httpx.TransportError(f"status {r.status_code}")
                        _said = (time.monotonic(), False)
                        break
                    except httpx.TransportError as e:
                        if wait is None:
                            raise LLMUnavailable(f"The embedding model didn't answer ({type(e).__name__}).") from e
                        time.sleep(wait)
                d = r.json()
                d = d.get("result") or d  # Cloudflare's own form: wrapped once more, and plain lists of numbers in the order asked for
                counted = d.get("meta") or {}  # Cloudflare's own count
                i = (d.get("usage") or {}).get("prompt_tokens") or int(counted.get("cost_metric_value_1") or 0) or sum(_tokens(len(t)) for t in batch)
                cost = float(counted.get("neurons") or 0) * NEURON_USD or i * s.hosted_price_embed / 1e6
                d["data"] = [row if isinstance(row, dict) else {"embedding": row} for row in d["data"]]
                rows = sorted(enumerate(d["data"]), key=lambda nr: nr[1].get("index", nr[0]))
                if len(rows) != len(batch):
                    raise LLMUnavailable("The embedding model sent back an incomplete answer.")
                out += [row["embedding"] for _, row in rows]
            finally:
                budget.settle(booked, held, cost, i)
    return out


def why_paused() -> str | None:
    """Why the AI can't write anything now, if it can't. MARGIN's own sum is only an estimate of a free allowance, so near its end, and after
    a refusal, the service itself is asked with one word: at most every few minutes, and a refused request uses nothing."""
    global _said
    now = budget.status()
    if (why := budget.paused(now)) or not get_settings().free_daily_allowance or not (_said[1] or now["last_day"]["used_up"]):
        return why
    if time.monotonic() - _said[0] >= ASK_AGAIN:
        _said = (time.monotonic(), _said[1])  # whoever comes at the same moment doesn't ask again
        with suppress(LLMUnavailable):  # other trouble, such as a lost connection, is told by the review itself
            embed_hosted(["ready"], patient=False)
    return budget.day_message(now["last_day"]["back_in_hours"]) if _said[1] else None
