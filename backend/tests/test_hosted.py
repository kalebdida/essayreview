"""The hosted model: streaming, the hard monthly limit, and that nothing changes to it by itself."""
import asyncio
import json
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from sqlalchemy import text

from app.config import HOSTED_SERVICES, Settings, get_settings
from app.db import engine
from app.llm import budget, hosted as hosted_mod, registry
from app.llm.base import LLMUnavailable
from app.llm.hosted import HostedProvider, embed_hosted


class Service(BaseHTTPRequestHandler):
    """Speaks the part of the OpenAI-compatible API that MARGIN uses."""
    seen: list = []
    script: list = []  # status codes to answer with first, or (code, body)
    silent: list = []  # seconds to wait before a word, for the first requests
    refuses = staticmethod(lambda body: False)  # forms of request this service answers with 400
    answer = '{"ok": true, "word": "margin"}'
    usage = {"prompt_tokens": 1000, "completion_tokens": 100}
    cut = False

    def log_message(self, *a):
        pass

    def _json(self, d, code=200):
        b = json.dumps(d).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if "/models/search" in self.path:  # Cloudflare
            Service.seen.append((self.path, self.headers["Authorization"], None))
            if Service.script[:1] == ["drop"]:
                Service.script.pop()
                self.close_connection = True  # and no answer
                return
            if Service.script:
                return self._json({"success": False, "errors": [{"code": 10000, "message": "Authentication error"}]}, Service.script.pop(0))
            both = {"gemma-4-26b-a4b-it": "@cf/google/gemma-4-26b-a4b-it", "bge-m3": "@cf/baai/bge-m3"}
            return self._json({"success": True, "result": [{"id": "0a1b", "name": name} for word, name in both.items() if f"search={word}&" in self.path + "&"]})
        self._json({"data": [{"id": "google/gemma-4-26B-A4B-it", "metadata": {"pricing": {"input_tokens": 0.07, "output_tokens": 0.34}}}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Service.seen.append((self.path, self.headers["Authorization"], body))
        if Service.script:
            code = Service.script.pop(0)
            code, says = code if isinstance(code, tuple) else (code, {"error": "secret request text"})
            if code != 200:
                return self._json(says, code)
        if Service.refuses(body):
            return self._json({"error": {"message": "secret request text"}}, 400)
        time.sleep(Service.silent.pop(0) if Service.silent else 0)
        if self.path.endswith("/embeddings"):
            rows = [{"index": i, "embedding": [float(len(t)), 1.0]} for i, t in enumerate(body["input"])]
            return self._json({"data": rows[::-1], "usage": {"prompt_tokens": 50}})
        if not body.get("stream"):
            return self._json({"choices": [{"message": {"content": self.answer}, "finish_reason": "stop"}], "usage": self.usage})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for i in range(0, len(self.answer), 5):
            self._send({"choices": [{"delta": {"content": self.answer[i:i + 5]}, "finish_reason": None}]})
        if not Service.cut:
            self._send({"choices": [{"delta": {}, "finish_reason": "stop"}]})
            self._send({"choices": [], "usage": self.usage})
            self.wfile.write(b"data: [DONE]\n\n")

    def _send(self, d):
        self.wfile.write(b"data: " + json.dumps(d).encode() + b"\n\n")


def _use(monkeypatch, service: str, base: str = "", **more):
    s = get_settings()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Service)
    threading.Thread(target=srv.serve_forever, args=(0.01,), daemon=True).start()
    known = {"ai_daily_budget_usd": 0.0, "hosted_extra": {}} | HOSTED_SERVICES[service]
    for k, v in (known | dict(llm_provider="hosted", hosted_service=service, hosted_api_key="k-123", ai_monthly_budget_usd=5.0,
                              hosted_url=f"http://127.0.0.1:{srv.server_port}{base}") | more).items():
        monkeypatch.setattr(s, k, v)
    monkeypatch.setattr(registry, "_provider", None)
    monkeypatch.setattr("app.llm.hosted.RETRY_WAITS", (0.01, 0.01))
    monkeypatch.setattr(hosted_mod, "_said", (-hosted_mod.ASK_AGAIN, False))
    monkeypatch.setattr(hosted_mod, "READ_EVERY", 0.01)
    Service.seen, Service.script, Service.cut, Service.refuses = [], [], False, staticmethod(lambda body: False)
    with engine.begin() as c:
        c.execute(text("DELETE FROM ai_spend"))
    return s, srv


def _set_clock(monkeypatch, day: int, time: str):
    monkeypatch.setattr(budget, "_now", lambda: datetime.fromisoformat(f"2031-01-{day:02}T{time}:00").replace(tzinfo=timezone.utc))


@pytest.fixture
def cloudflare(monkeypatch):
    s, srv = _use(monkeypatch, "cloudflare", "/accounts/{account}/ai/v1", cloudflare_account_id="0123456789abcdef" * 2)
    _set_clock(monkeypatch, 1, "12:00")
    yield s
    srv.shutdown()


@pytest.fixture
def hosted(monkeypatch):
    s, srv = _use(monkeypatch, "deepinfra")
    yield s
    srv.shutdown()


def ask(**kw):
    return asyncio.run(HostedProvider().generate("system", "essay", options={"num_predict": 200}, **kw))


def test_an_answer_is_streamed_and_its_cost_is_booked(hosted):
    texts = []

    async def on_text(t):
        texts.append(t)
    r = ask(json_schema={"type": "object"}, on_text=on_text)
    assert json.loads(r.text) == {"ok": True, "word": "margin"} and r.output_tokens == 100
    assert texts and Service.answer.startswith(texts[0])
    path, auth, body = Service.seen[0]
    assert path == "/chat/completions" and auth == "Bearer k-123" and body["max_tokens"] == 200
    assert body["response_format"]["json_schema"]["schema"] == {"type": "object"}
    st = budget.status()
    assert st["calls"] == 1 and st["input_tokens"] == 1000
    assert abs(st["spent_usd"] - (1000 * .07 + 100 * .34) / 1e6) < 1e-4
    with engine.begin() as c:
        assert c.execute(text("SELECT reserved FROM ai_spend")).scalar() == pytest.approx(0, abs=1e-12)


def test_the_limit_stops_calls_before_they_are_made(hosted, monkeypatch):
    monkeypatch.setattr(hosted, "ai_monthly_budget_usd", 0.00001)
    with pytest.raises(budget.BudgetReached, match="Reviews and answers are paused: this month"):
        ask()
    assert Service.seen == []


@pytest.mark.parametrize("limit", ["ai_monthly_budget_usd", "ai_daily_budget_usd"])
def test_calls_at_the_same_time_cannot_pass_the_limit_together(hosted, monkeypatch, limit):
    one = 0.001
    monkeypatch.setattr(hosted, limit, 10 * one)
    ok, no = [], []

    def go():
        try:
            ok.append(budget.reserve(one))
        except budget.BudgetReached:
            no.append(1)
    ts = [threading.Thread(target=go) for _ in range(25)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(ok) in (9, 10) and len(ok) + len(no) == 25  # 9 when ten small numbers add up to a hair more than the limit


def test_reading_books_leaves_most_of_the_month_to_students(hosted):
    budget.settle(budget.reserve(2.6), 2.6, 2.6)  # of 5 dollars
    with budget.background(), pytest.raises(budget.BudgetReached):
        budget.reserve(0.001)
    budget.reserve(0.001)


def test_a_call_cut_off_by_a_restart_counts_as_spent(hosted):
    budget.reserve(0.5)
    budget.release_stale()
    assert budget.status()["spent_usd"] == 0.5


def test_a_busy_service_is_asked_again_and_a_refusal_is_explained_without_its_text(hosted):
    Service.script = [503, 429]
    assert ask().text == Service.answer
    for code, words in ((401, "key"), (402, "credit"), (400, "error 400")):
        Service.script = [code]
        with pytest.raises(LLMUnavailable, match=words) as e:
            ask()
        assert "secret" not in str(e.value)
    Service.script = [503, 503, 503]
    with pytest.raises(LLMUnavailable, match="busy"):
        ask()


def test_an_answer_without_a_bill_is_still_counted(hosted):
    Service.cut = True
    ask()
    assert budget.status()["output_tokens"] > 0


def test_stopping_a_review_still_counts_what_was_written(hosted):
    stop = threading.Event()
    stop.set()
    with pytest.raises(asyncio.CancelledError):
        ask(cancel_event=stop)
    assert budget.status()["input_tokens"] > 0


@pytest.fixture
def as_cloudflare_really_answers(cloudflare, monkeypatch):
    """The form of a real answer, seen on 2026-12-22: every piece counts itself, and only the last line has the total."""
    plain = Service._send

    def send(self, d):
        if not d["choices"]:
            d = {"response": "", "usage": {"prompt_tokens": 1000, "completion_tokens": 100, "prompt_tokens_details": {"cached_tokens": 800}, "neurons": 8.2}}
        elif d["choices"][0]["delta"].get("content"):
            d["usage"] = {"prompt_tokens": 0, "completion_tokens": 1, "neurons": 0.0273}
        plain(self, d)
    monkeypatch.setattr(Service, "_send", send)


def _booked() -> tuple:
    with engine.connect() as c:
        return tuple(c.execute(text("SELECT usd, input_tokens, output_tokens, reserved FROM ai_spend WHERE period = :p"), {"p": budget.hour()}).first())


def test_cloudflares_own_count_is_booked(as_cloudflare_really_answers):
    """It is lower than the list price when the model still remembered the instructions."""
    r = ask()
    assert json.loads(r.text) == json.loads(Service.answer) and (r.prompt_tokens, r.output_tokens) == (1000, 100)
    assert _booked() == (pytest.approx(8.2 * 0.011 / 1000), 1000, 100, pytest.approx(0, abs=1e-12))


def test_a_review_stopped_halfway_is_booked_for_what_was_written(as_cloudflare_really_answers, monkeypatch):
    """The last count before the stop is "1 word": booking that would let students get past the limit."""
    monkeypatch.setattr(Service, "answer", "x" * 2000)  # sent in 400 pieces
    monkeypatch.setattr(hosted_mod, "TEXT_EVERY", 0)
    stop = threading.Event()

    async def halfway(n):
        if n >= 200:
            stop.set()
    with pytest.raises(asyncio.CancelledError):
        ask(cancel_event=stop, on_progress=halfway)
    usd, i, o, held = _booked()
    assert o >= 200 and i > 0 and usd >= i * 0.10 / 1e6 + 200 * 0.30 / 1e6 and held == pytest.approx(0, abs=1e-12)


def _copies(monkeypatch) -> list:
    """Which copy of the model each request asks for."""
    seen, whole = [], Service.do_POST

    def note(self):
        seen.append(self.headers["x-session-affinity"])
        whole(self)
    monkeypatch.setattr(Service, "do_POST", note)
    return seen


def test_each_set_of_instructions_has_its_own_copy_of_the_model(cloudflare, monkeypatch):
    """It still remembers them, and the parts of a report don't queue behind each other. The word is the same for every student."""
    seen = _copies(monkeypatch)
    for system, essay in (("judge it", "one essay"), ("ask about it", "one essay"), ("judge it", "another essay")):
        asyncio.run(HostedProvider().generate(system, essay, options={"num_predict": 200}))
    assert seen[0] == seen[2] != seen[1] and all(x.startswith("margin-") for x in seen)
    monkeypatch.setattr(cloudflare, "hosted_service", "deepinfra")
    ask()
    assert seen[3] is None


@pytest.fixture()
def sent(monkeypatch):
    """What the service got to send before MARGIN hung up."""
    sent, plain = [], Service._send

    def send(self, d):
        sent.append(d)
        try:
            plain(self, d)
        except OSError:
            raise ConnectionAbortedError from None
    monkeypatch.setattr(Service, "_send", send)
    monkeypatch.setattr(ThreadingHTTPServer, "handle_error", lambda *a: None)
    return sent


@pytest.mark.parametrize("blanks", ["\n", " ", "\t \n"])
def test_a_model_that_writes_only_blanks_is_stopped(cloudflare, monkeypatch, sent, blanks):
    """Seen on 2026-12-22: held to a form, the model wanted to go on where the form ends, and wrote blanks up to its limit, for a minute."""
    monkeypatch.setattr(Service, "answer", '{"notes": [{"a": "x   y"}, {"a": "z"}, {"a": "unfin"' + blanks * 400_000)
    r = ask(json_schema={"type": "object"})
    assert json.loads(r.text) == {"notes": [{"a": "x   y"}, {"a": "z"}]} and r.raw["done_reason"] == "stuck"
    assert len(sent) < 60_000 and _booked()[2] > 0 and _booked()[3] == pytest.approx(0, abs=1e-12)
    monkeypatch.setattr(Service, "answer", '{"notes": [' + " " * 30 + '{"a": "z"}]}')  # an indented answer is fine
    r = ask(json_schema={"type": "object"})
    assert json.loads(r.text) == {"notes": [{"a": "z"}]} and r.raw["done_reason"] == "stop"


def test_a_model_that_goes_round_in_circles_is_stopped(cloudflare, monkeypatch, sent):
    monkeypatch.setattr(Service, "answer", '{"notes": [{"a": "one"}, ' + '{"a": "The same thing about the rice, once more, in the same words."}, ' * 40_000)
    r = ask(json_schema={"type": "object"})
    notes = json.loads(r.text)["notes"]
    assert r.raw["done_reason"] == "stuck" and notes[0] == {"a": "one"} and 4 <= len(notes) < 200 and len(sent) < 60_000


def test_a_busy_copy_of_the_model_is_not_asked_twice(cloudflare, monkeypatch):
    seen = _copies(monkeypatch)
    Service.script = [503]
    r = ask()
    assert json.loads(r.text)["ok"] and seen[0].startswith("margin-") and seen[1:] == [None] and r.raw["turned_away"] == 1


def test_a_report_is_written_in_parts_only_while_there_is_plenty_left(cloudflare, monkeypatch):
    """That is faster but uses more, so the last part of a day or month goes to more students instead."""
    p = HostedProvider()
    assert p.in_parts()
    budget.reserve(0.7 * 0.11)
    assert p.in_parts()
    budget.reserve(0.15 * 0.11)
    assert not p.in_parts()
    _set_clock(monkeypatch, 3, "12:00")
    assert p.in_parts()
    budget.reserve(0.8 * cloudflare.ai_monthly_budget_usd)
    _set_clock(monkeypatch, 5, "12:00")
    budget.release_stale()
    assert not p.in_parts()


def test_embeddings_are_booked_by_cloudflares_own_count(cloudflare, monkeypatch):
    whole = Service._json
    monkeypatch.setattr(Service, "_json", lambda self, d, code=200: whole(self, {"result": {"data": [[1.0], [2.0]], "meta": {"cost_metric_value_1": 37, "neurons": 0.04}}}, code))
    assert embed_hosted(["a", "b"]) == [[1.0], [2.0]]
    assert _booked() == (pytest.approx(0.04 * 0.011 / 1000), 37, 0, pytest.approx(0, abs=1e-12))


def test_embeddings_come_back_in_order(hosted):
    assert [v[0] for v in embed_hosted(["a", "bbb", "cc"])] == [1, 3, 2]
    assert Service.seen[0][2]["model"] == "BAAI/bge-m3"


def test_embeddings_in_cloudflares_own_form_work_too(cloudflare, monkeypatch):
    """What the Worker in deploy/cloudflare-worker.js passes on unread: plain lists, with or without a wrapper."""
    whole = Service._json
    for wrap in (lambda d: d, lambda d: {"result": d, "success": True}):
        monkeypatch.setattr(Service, "_json", lambda self, d, code=200: whole(self, wrap({"shape": [2, 2], "data": [[1.0, 0.0], [0.0, 1.0]]}) if "data" in d else d, code))
        assert embed_hosted(["a", "b"]) == [[1.0, 0.0], [0.0, 1.0]]


def test_the_site_says_who_runs_the_model(client, hosted, admin_h):
    assert client.get("/api/live").json()["ai"] == {"hosted": True, "by": "DeepInfra"}
    assert not registry.inference_is_local()
    assert registry.active_model() == "google/gemma-4-26B-A4B-it"
    m = client.get("/api/admin/models", headers=admin_h).json()
    assert m["health"]["ok"] and m["health"]["budget"]["limit_usd"] == 5.0 and [c["installed"] for c in m["catalog"]] == [True, False]


WAYS_SEEN = {"stream": lambda b: b.get("stream") and "response_format" in b, "whole": lambda b: not b.get("stream") and "response_format" in b,
             "words": lambda b: b.get("stream") and "response_format" not in b and "JSON schema" in b["messages"][0]["content"]}


def test_cloudflare_is_asked_in_its_own_way(cloudflare):
    r = ask(json_schema={"type": "object"})
    assert json.loads(r.text)["ok"]
    path, auth, body = Service.seen[0]
    assert path == "/accounts/0123456789abcdef0123456789abcdef/ai/v1/chat/completions" and auth == "Bearer k-123"
    assert body["model"] == "@cf/google/gemma-4-26b-a4b-it" and body["max_completion_tokens"] == 200
    assert body["chat_template_kwargs"] == {"enable_thinking": False} and WAYS_SEEN["stream"](body)
    embed_hosted(["a"])
    assert Service.seen[1][0].endswith("/ai/v1/embeddings") and Service.seen[1][2] == {"model": "@cf/baai/bge-m3", "input": ["a"]}


@pytest.mark.parametrize("ways", [["stream"], ["stream", "whole"], ["stream", "whole", "words"]])
def test_a_service_that_refuses_one_way_of_asking_is_asked_another_way(cloudflare, ways):
    """Cloudflare's guide says that answers in a fixed form can't be streamed; its description of this model says they can."""
    Service.refuses = staticmethod(lambda b: any(WAYS_SEEN[w](b) for w in ways[:-1]))
    p = HostedProvider()
    for _ in range(2):
        r = asyncio.run(p.generate("system", "essay", options={"num_predict": 200}, json_schema={"type": "object"}))
        assert json.loads(r.text)["word"] == "margin" and r.raw["done_reason"] == "stop"
    assert [next(w for w, f in WAYS_SEEN.items() if f(b)) for _, _, b in Service.seen] == ways + ways[-1:]  # remembered the second time
    assert budget.status()["calls"] == 2 and budget.status()["input_tokens"] == 2000


def test_reading_leaves_half_of_every_24_hours_to_students(cloudflare, monkeypatch):
    """The night's reading once used up the next day's reviews: the service counts the last 24 hours and doesn't start again at midnight."""
    def reading_may(usd: float = 0.001) -> bool:
        try:
            with budget.background():
                budget.settle(budget.reserve(usd), usd, usd)
            return True
        except budget.BudgetReached:
            return False
    budget.settle(budget.reserve(0.02), 0.02, 0.02)  # students, at noon
    _set_clock(monkeypatch, 1, "23:30")
    assert reading_may(0.03) and not reading_may(0.006)  # 45% of the allowance is used, by whoever it was
    _set_clock(monkeypatch, 2, "00:10")
    assert not reading_may(0.006)  # a new day, and nothing has changed
    _set_clock(monkeypatch, 2, "12:59")
    assert not reading_may(0.006)
    _set_clock(monkeypatch, 2, "13:00")  # what students used is a day old now
    assert reading_may(0.02) and not reading_may(0.006)
    _set_clock(monkeypatch, 3, "00:00")
    assert reading_may(0.03)
    assert budget.status()["last_day"] == {"share_used": pytest.approx(0.05 / 0.11, abs=1e-3), "calls": 2, "used_up": False, "back_in_hours": None}


def test_near_the_end_of_a_free_allowance_the_service_itself_is_asked(cloudflare, monkeypatch):
    """MARGIN's sum is only an estimate of the service's own counter, so it doesn't send a student away by itself."""
    asked = lambda: [b["input"] for path, _, b in Service.seen if path.endswith("/embeddings")]  # noqa: E731
    assert registry.why_paused() is None and not Service.seen  # nothing to ask about
    budget.settle(budget.reserve(0.1), 0.1, 0.1085)
    assert budget.status()["last_day"]["used_up"] and budget.status()["last_day"]["back_in_hours"] == 24
    assert registry.why_paused() is None and asked() == [["ready"]]
    ask()  # and a review is written, although the sum is over the limit
    no = (429, {"errors": [{"code": 4006}]})
    Service.script = [no]
    with pytest.raises(budget.BudgetReached):
        ask()
    n = len(Service.seen)
    assert "in about 24 hours, by themselves" in registry.why_paused() and "in about 24 hours" in asyncio.run(HostedProvider().health())["error"]
    assert not [1 for path, _, _ in Service.seen[n:] if "embeddings" in path]  # it has just said no
    later = lambda: monkeypatch.setattr(hosted_mod, "_said", (time.monotonic() - hosted_mod.ASK_AGAIN, True))  # noqa: E731
    later()
    Service.script = [no]
    assert "are paused" in registry.why_paused() and Service.script == []  # asked again, and still no
    _set_clock(monkeypatch, 2, "09:00")
    assert "in about 4 hours" in registry.why_paused()
    later()
    assert registry.why_paused() is None and registry.why_paused() is None and len(asked()) == 3  # yes, and that is remembered too


def test_a_refusal_that_the_own_count_does_not_explain(cloudflare):
    """Something else used the same account: there is no hour to name."""
    Service.script = [(429, {"errors": [{"code": 4006}]})]
    with pytest.raises(budget.BudgetReached, match="asks for more every few minutes"):
        ask()


def test_an_own_limit_for_a_day_is_a_hard_one(hosted, monkeypatch):
    """At a service that costs money the sum decides, and nothing is sent."""
    monkeypatch.setattr(hosted, "ai_daily_budget_usd", 0.11)
    _set_clock(monkeypatch, 1, "12:00")
    ask()
    assert budget.status()["last_day"]["share_used"] == pytest.approx((1000 * .10 + 100 * .40) / 1e6 / 0.11, abs=1e-3)
    budget.settle(budget.reserve(0.1), 0.1, 0.1099)
    n = len(Service.seen)
    with pytest.raises(budget.BudgetReached, match="24 hours is used up.*in about 24 hours"):
        ask()
    assert "are paused" in registry.why_paused() and len(Service.seen) == n
    with engine.begin() as c:  # and the refused call isn't left on the month's bill
        assert c.execute(text("SELECT max(reserved) FROM ai_spend")).scalar() == pytest.approx(0, abs=1e-12)
    _set_clock(monkeypatch, 2, "13:00")
    assert registry.why_paused() is None
    budget.reserve(0.05)


def test_when_the_day_is_used_up_nothing_is_started(client, cloudflare, user_h):
    """Someone who presses Run is told at once. Before, every press left a failed review and one more version behind."""
    e = client.post("/api/essays", json={"title": "Late", "content_html": f"<p>{'My grandmother measures rice by hand. ' * 6}</p>"}, headers=user_h).json()["id"]
    budget.settle(budget.reserve(0.1), 0.1, 0.1075)  # less is left than a review needs
    versions = len(client.get(f"/api/essays/{e}/versions", headers=user_h).json())
    Service.script = [(429, {"errors": [{"code": 4006}]})]
    r = client.post(f"/api/essays/{e}/reviews", json={"mode": "grammar"}, headers=user_h)
    assert r.status_code == 503 and "Reviews and answers are paused" in r.json()["detail"] and "in about 24 hours" in r.json()["detail"]
    assert client.get(f"/api/essays/{e}/reviews", headers=user_h).json() == [] and len(client.get(f"/api/essays/{e}/versions", headers=user_h).json()) == versions
    assert not client.get("/api/me/dashboard", headers=user_h).json()["ai"]["ok"]


@pytest.mark.parametrize("says", [{"errors": [{"code": 4006, "message": "secret"}]}, {"error": {"code": "3036", "message": "secret"}},
                                  {"message": "4006: you have used up your daily free allocation of 10,000 neurons"}])
def test_the_companys_own_daily_allowance_is_explained(cloudflare, says):
    Service.script = [(429, says)]
    with pytest.raises(budget.BudgetReached, match="are paused: what the AI may do in 24 hours") as e:
        ask()
    assert "secret" not in str(e.value) and len(Service.seen) == 1
    p = HostedProvider()
    assert "in 24 hours is used up" in asyncio.run(p.health())["error"]
    ask()  # it answers again: the notice goes
    assert asyncio.run(p.health())["ok"]


def test_one_lost_connection_is_not_an_outage(cloudflare):
    Service.script = ["drop"]
    assert asyncio.run(HostedProvider().health())["ok"]
    Service.script = ["drop"] * 4  # gone: said in words anyone understands
    says = asyncio.run(HostedProvider().health())
    assert not says["ok"] and says["error"] == "Cloudflare can't be reached right now. Please try again in a minute."


def test_a_wrong_key_or_account_is_noticed_before_a_review(client, cloudflare, admin_h, monkeypatch):
    m = client.get("/api/admin/models", headers=admin_h).json()
    assert m["health"]["ok"] and m["catalog"][0]["installed"] and m["health"]["budget"]["last_day"]["share_used"] == 0
    assert client.get("/api/live").json()["ai"] == {"hosted": True, "by": "Cloudflare"}
    Service.script = [403]
    assert "refused MARGIN's key or the account ID" in asyncio.run(HostedProvider().health())["error"]
    monkeypatch.setattr(cloudflare, "cloudflare_account_id", "")
    assert "MARGIN_CLOUDFLARE_ACCOUNT_ID" in asyncio.run(HostedProvider().health())["error"]
    n = len(Service.seen)
    for call in (ask, lambda: embed_hosted(["a"])):
        with pytest.raises(LLMUnavailable):
            call()
    assert len(Service.seen) == n


def test_before_the_ai_is_connected_people_read_plain_words(client, cloudflare, admin_h, user_h, monkeypatch):
    """The site can be online before its AI: students are told so without setting names, and only the admin pages say what is missing."""
    ai = client.get("/api/me/dashboard", headers=user_h).json()["ai"]
    assert ai["ok"] and not ai["waiting"] and ai["message"] is None
    assert client.get("/api/supply", headers=admin_h).json()["ai_waiting"] is False
    monkeypatch.setattr(cloudflare, "cloudflare_account_id", "")
    ai = client.get("/api/me/dashboard", headers=user_h).json()["ai"]
    assert not ai["ok"] and ai["waiting"] and ai["message"] == "The AI that writes them still has to be connected."
    with pytest.raises(LLMUnavailable, match="aren't switched on yet") as e:
        ask()
    assert "MARGIN_" not in str(e.value) and "Cloudflare" not in str(e.value)
    assert client.get("/api/supply", headers=admin_h).json()["ai_waiting"] is True
    n = len(Service.seen)
    assert "MARGIN_CLOUDFLARE_ACCOUNT_ID" in client.get("/api/admin/models", headers=admin_h).json()["health"]["error"]
    assert len(Service.seen) == n  # without an account there is nobody to ask


def test_the_service_fills_in_what_is_not_set():
    s = Settings(hosted_api_key="k", cloudflare_account_id=" https://dash.cloudflare.com/0123456789ABCDEF0123456789abcdef/ai/workers-ai ")
    assert s.hosted_base == "https://api.cloudflare.com/client/v4/accounts/0123456789abcdef0123456789abcdef/ai/v1" and not s.hosted_problem
    assert (s.hosted_name, s.hosted_price_out, s.ai_daily_budget_usd) == ("Cloudflare", 0.30, 0.11)
    assert Settings(hosted_api_key="k", cloudflare_account_id="my account").hosted_problem.startswith("Cloudflare's account ID is missing")
    d = Settings(hosted_service="deepinfra", hosted_price_in=0.09)
    assert (d.hosted_name, d.hosted_price_in, d.ai_daily_budget_usd, d.hosted_extra) == ("DeepInfra", 0.09, 0.0, {})
    own = Settings(hosted_url="https://ai.example.org/v1", hosted_model="m", hosted_api_key="k")
    assert (own.hosted_name, own.ai_daily_budget_usd, own.hosted_extra, own.hosted_problem) == ("ai.example.org", 0.0, {}, "")
    assert "doesn't know" in Settings(hosted_service="typo", hosted_api_key="k").hosted_problem


def test_long_texts_are_sent_in_smaller_groups(cloudflare):
    n = 5
    assert len(embed_hosted(["x" * 40_000] * n)) == n and [len(b["input"]) for _, _, b in Service.seen] == [2, 2, 1]


def test_a_local_installation_never_uses_the_hosted_model(client):
    s = get_settings()
    assert s.llm_provider == "ollama" and s.embedder == ("ollama", "nomic-embed-text")
    assert client.get("/api/live").json()["ai"] == {"hosted": False}
    assert type(registry.get_provider()).__name__ == "OllamaProvider"


def test_a_note_that_repeats_a_book_is_dropped():
    from app.analysis.engine import drop_borrowed
    from app.analysis.grounding import plain_words
    book = plain_words("The best essays begin in the middle of a moment the writer still remembers clearly years later.")
    out = {"weaknesses": [{"quote": "x", "point": "P1 should begin in the middle of a moment the writer still remembers clearly."}, {"quote": "y", "point": "P2 names no result."}]}
    stats = {}
    drop_borrowed(out, book, "My own essay text.", stats)
    assert [w["quote"] for w in out["weaknesses"]] == ["y"] and stats["borrowed_dropped"] == 1


@pytest.mark.parametrize("url, schema, storage", [
    ("postgresql://postgres.abc:pw@aws-0-eu-central-1.pooler.supabase.com:5432/postgres?sslmode=require", "margin", "Supabase"),
    ("postgresql://margin:pw@db:5432/margin", "", ""), ("sqlite:///data/margin.db", "", ""),
    ("postgresql://u:pw@supabase.com.example.org/x", "", "")])
def test_a_hosted_database_is_named_and_kept_apart(monkeypatch, url, schema, storage):
    monkeypatch.delenv("MARGIN_DATABASE_SCHEMA", raising=False)  # set when the suite itself runs in its own schema
    s = Settings(database_url=url)
    assert (s.schema, s.storage_name) == (schema, storage)


POOLER = "postgresql://postgres.abc:{}@aws-0-eu-central-1.pooler.supabase.com:5432/postgres"


@pytest.mark.parametrize("url", [POOLER.format("[YOUR-PASSWORD]"), f'  "{POOLER.format("old")}" ', POOLER.format("p@ss/word")])
def test_the_password_can_be_given_on_its_own(url):
    """Pasted as Supabase hands it out: nobody has to edit an address, and no character in a password can break it."""
    from sqlalchemy.engine import make_url
    s = Settings(database_url=url, database_password=" a@b#c/d:e% \n")
    u = make_url(s.database_url)
    assert (u.username, u.password, u.host, u.port) == ("postgres.abc", "a@b#c/d:e%", "aws-0-eu-central-1.pooler.supabase.com", 5432)
    assert s.database_problem == "" and s.schema and s.storage_name == "Supabase"


@pytest.mark.parametrize("url, says", [
    (POOLER.format("[YOUR-PASSWORD]"), "password is missing"), (POOLER.format("secretpw").replace("5432", "6543"), "transaction pooler"),
    ("postgresql://postgres:secretpw@db.abc.supabase.co:5432/postgres", "direct address"), ("not an address", "isn't a database address"),
    ("postgresql://u:secretpw@127.0.0.1:1/x", "could not be reached")])
def test_a_wrong_address_is_explained_without_repeating_it(monkeypatch, capsys, url, says):
    from app.services import database_ready
    monkeypatch.setattr(database_ready, "get_settings", lambda: Settings(database_url=url))
    assert database_ready.main(tries=2, pause=0) == 1
    out = capsys.readouterr().out
    assert says in out and "secretpw" not in out and "abc" not in out


@pytest.mark.parametrize("answer, says", [('password authentication failed for user "postgres"', "the password"), ("Tenant or user not found", "aws-1")])
def test_a_refused_login_is_tried_only_once(monkeypatch, capsys, answer, says):
    from sqlalchemy.exc import OperationalError
    from app.services import database_ready
    tried = []

    def refuse(*a, **k):
        tried.append(1)
        raise OperationalError("connect", {}, Exception(f"FATAL: {answer}"))
    monkeypatch.setattr(database_ready, "create_engine", refuse)
    monkeypatch.setattr(database_ready, "get_settings", lambda: Settings(database_url=POOLER.format("pw")))
    assert database_ready.main(pause=0, rest=0) == 1 and len(tried) == 1
    out = capsys.readouterr().out
    assert "refused" in out and says in out


def test_essays_never_travel_to_supabase_unencrypted():
    from sqlalchemy.engine import make_url
    assert make_url(Settings(database_url=POOLER.format("pw")).database_url).query["sslmode"] == "require"
    assert make_url(Settings(database_url=POOLER.format("pw") + "?sslmode=verify-full").database_url).query["sslmode"] == "verify-full"
    assert "sslmode" not in Settings(database_url="postgresql://u:p@db:5432/margin").database_url


def _website(work):
    """Run `work` the way the website does: in the event loop that keeps its connections open."""
    async def go():
        async with hosted_mod.connections():
            return await work()
    return asyncio.run(go())


def test_the_website_keeps_its_connections_to_the_service(hosted, monkeypatch):
    """Opening one takes a small server longer than most answers do. The reader in the background isn't in the website's loop and opens its own."""
    opened, setup, answer = [], Service.setup, Service.do_POST

    class Pieces:
        def __init__(self, out):
            self.write = lambda b: out.write(f"{len(b):x}\r\n".encode() + b + b"\r\n")

    def end_headers(self):
        self.send_header("Transfer-Encoding", "chunked")
        BaseHTTPRequestHandler.end_headers(self)
        self.wfile = Pieces(self.wfile)

    def do_POST(self):  # a service that lets the connection stay open after an answer
        out = self.wfile
        answer(self)
        self.wfile = out
        out.write(b"0\r\n\r\n")
    for name, f in dict(protocol_version="HTTP/1.1", end_headers=end_headers, do_POST=do_POST, setup=lambda self: opened.append(1) or setup(self)).items():
        monkeypatch.setattr(Service, name, f)

    async def three():
        for _ in range(3):
            r = await HostedProvider().generate("system", "essay", options={"num_predict": 200})
            assert json.loads(r.text)["ok"]
    _website(three)
    assert len(opened) == 1
    ask()
    assert len(opened) == 2


def test_parts_that_start_together_are_booked_together(cloudflare, monkeypatch):
    booked, reserve = [], budget.reserve
    monkeypatch.setattr(budget, "reserve", lambda usd: booked.append(usd) or reserve(usd))

    async def five():
        p = HostedProvider()
        return await asyncio.gather(*(p.generate("system", "essay", options={"num_predict": 200}) for _ in range(5)))
    assert len(_website(five)) == 5 and len(booked) == 1
    usd, i, o, held = _booked()
    assert held == pytest.approx(0, abs=1e-12) and usd > 0 and (i, o) == (5000, 500)


def test_a_part_stopped_while_it_is_being_booked_gives_its_share_back(cloudflare, monkeypatch):
    reserve = budget.reserve
    monkeypatch.setattr(budget, "reserve", lambda usd: time.sleep(0.05) or reserve(usd))

    async def stop_one():
        p = HostedProvider()
        stays, goes = (asyncio.ensure_future(p.generate("system", "essay", options={"num_predict": 200})) for _ in range(2))
        await asyncio.sleep(0.02)
        goes.cancel()
        await stays
        with pytest.raises(asyncio.CancelledError):
            await goes
        await asyncio.sleep(0.1)
    _website(stop_one)
    assert len(Service.seen) == 1 and _booked()[3] == pytest.approx(0, abs=1e-12)


def test_another_copy_is_asked_when_the_first_one_stays_silent(cloudflare, monkeypatch):
    """Seen on 2026-12-22: two of five parts waited 20 seconds for their first word, the others half a second."""
    monkeypatch.setattr(hosted_mod, "SLOW_START", 0.1)
    monkeypatch.setattr(hosted_mod, "TEXT_EVERY", 0)
    monkeypatch.setattr(Service, "silent", [1.5, 1.5])  # the second one can be slow as well
    heard = []

    async def on_text(t):
        heard.append(t)
    t = time.monotonic()

    async def one():
        r = await HostedProvider().generate("system", "essay", options={"num_predict": 200}, on_text=on_text)
        return r, time.monotonic() - t
    r, took = asyncio.run(one())
    assert json.loads(r.text)["ok"] and took < 1 and r.raw["copies"] == 3 and 200 <= r.duration_ms < 1000 and r.raw["prompt_eval_duration"] >= 2e8
    assert len(Service.seen) == 3 and heard and all(r.text.startswith(h) for h in heard)
    usd, i, o, held = _booked()  # what the silent ones were given to read is counted too, in case the service counts it
    assert held == pytest.approx(0, abs=1e-12) and 1000 < i < 1050 and o == 100
    monkeypatch.setattr(Service, "silent", [0.3])
    ask()
    assert len(Service.seen) == 4  # work in the background can wait


def test_the_first_copy_goes_on_when_a_second_one_cannot_be_paid(cloudflare, monkeypatch):
    monkeypatch.setattr(hosted_mod, "SLOW_START", 0.1)
    monkeypatch.setattr(Service, "silent", [0.4])
    calls, reserve = [], budget.reserve

    def only_once(usd):  # and then it isn't tried a third time
        calls.append(usd)
        if len(calls) > 1:
            raise LLMUnavailable("used up")
        return reserve(usd)
    monkeypatch.setattr(budget, "reserve", only_once)

    async def on_text(t):
        pass
    r = asyncio.run(HostedProvider().generate("system", "essay", options={"num_predict": 200}, on_text=on_text))
    assert json.loads(r.text)["ok"] and len(calls) == 2 and len(Service.seen) == 1 and _booked()[3] == pytest.approx(0, abs=1e-12)


def test_when_both_copies_fail_the_student_reads_why(cloudflare, monkeypatch):
    monkeypatch.setattr(hosted_mod, "SLOW_START", 0.05)
    monkeypatch.setattr(hosted_mod, "RETRY_WAITS", (0.1,))
    monkeypatch.setattr(Service, "script", [500] * 9)

    async def on_text(t):
        pass
    with pytest.raises(LLMUnavailable, match="busy or stopped"):
        asyncio.run(HostedProvider().generate("system", "essay", options={"num_predict": 200}, on_text=on_text))
    assert _booked()[0] == 0 and _booked()[3] == pytest.approx(0, abs=1e-12)  # nothing was answered, so nothing is counted
