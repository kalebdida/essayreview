"""The hosted model: streaming, the hard monthly limit, and that nothing changes to it by itself."""
import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from sqlalchemy import text

from app.config import get_settings
from app.db import engine
from app.llm import budget, registry
from app.llm.base import LLMUnavailable
from app.llm.hosted import HostedProvider, embed_hosted


class Service(BaseHTTPRequestHandler):
    """Speaks the part of the OpenAI-compatible API that MARGIN uses."""
    seen: list = []
    script: list = []  # status codes to answer with first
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
        self._json({"data": [{"id": "google/gemma-4-26B-A4B-it", "metadata": {"pricing": {"input_tokens": 0.07, "output_tokens": 0.34}}}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Service.seen.append((self.path, self.headers["Authorization"], body))
        if Service.script:
            code = Service.script.pop(0)
            if code != 200:
                return self._json({"error": "secret request text"}, code)
        if self.path.endswith("/embeddings"):
            rows = [{"index": i, "embedding": [float(len(t)), 1.0]} for i, t in enumerate(body["input"])]
            return self._json({"data": rows[::-1], "usage": {"prompt_tokens": 50}})
        self.send_response(200)
        self.end_headers()
        for i in range(0, len(self.answer), 5):
            self._send({"choices": [{"delta": {"content": self.answer[i:i + 5]}, "finish_reason": None}]})
        if not Service.cut:
            self._send({"choices": [{"delta": {}, "finish_reason": "stop"}]})
            self._send({"choices": [], "usage": self.usage})
            self.wfile.write(b"data: [DONE]\n\n")

    def _send(self, d):
        self.wfile.write(b"data: " + json.dumps(d).encode() + b"\n\n")


@pytest.fixture
def hosted(monkeypatch):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Service)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    s = get_settings()
    for k, v in dict(llm_provider="hosted", hosted_url=f"http://127.0.0.1:{srv.server_port}", hosted_api_key="k-123", ai_monthly_budget_usd=5.0).items():
        monkeypatch.setattr(s, k, v)
    monkeypatch.setattr(registry, "_provider", None)
    monkeypatch.setattr("app.llm.hosted.RETRY_WAITS", (0.01, 0.01))
    Service.seen, Service.script, Service.cut = [], [], False
    with engine.begin() as c:
        c.execute(text("DELETE FROM ai_spend"))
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
    with pytest.raises(budget.BudgetReached, match="Reviews are paused"):
        ask()
    assert Service.seen == []


def test_calls_at_the_same_time_cannot_pass_the_limit_together(hosted, monkeypatch):
    one = 0.001
    monkeypatch.setattr(hosted, "ai_monthly_budget_usd", 10 * one)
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
    budget.settle(budget.reserve(2.1), 2.1, 2.1)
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


def test_embeddings_come_back_in_order(hosted):
    assert [v[0] for v in embed_hosted(["a", "bbb", "cc"])] == [1, 3, 2]
    assert Service.seen[0][2]["model"] == "BAAI/bge-m3"


def test_the_site_says_who_runs_the_model(client, hosted, admin_h):
    assert client.get("/api/live").json()["ai"] == {"hosted": True, "by": "DeepInfra"}
    assert not registry.inference_is_local()
    assert registry.active_model() == "google/gemma-4-26B-A4B-it"
    m = client.get("/api/admin/models", headers=admin_h).json()
    assert m["health"]["ok"] and m["health"]["budget"]["limit_usd"] == 5.0 and [c["installed"] for c in m["catalog"]] == [True, False]


def test_a_local_installation_never_uses_the_hosted_model(client):
    s = get_settings()
    assert s.llm_provider == "ollama" and s.embedder == ("ollama", "nomic-embed-text")
    assert client.get("/api/live").json()["ai"] == {"hosted": False}
    assert type(registry.get_provider()).__name__ == "OllamaProvider"


def test_a_note_that_repeats_a_book_is_dropped():
    from app.analysis.engine import drop_borrowed
    book = [{"text": "The best essays begin in the middle of a moment the writer still remembers clearly years later."}]
    out = {"weaknesses": [{"quote": "x", "point": "P1 should begin in the middle of a moment the writer still remembers clearly."}, {"quote": "y", "point": "P2 names no result."}]}
    stats = {}
    drop_borrowed(out, book, "My own essay text.", stats)
    assert [w["quote"] for w in out["weaknesses"]] == ["y"] and stats["borrowed_dropped"] == 1


@pytest.mark.parametrize("url, schema, storage", [
    ("postgresql://postgres.abc:pw@aws-0-eu-central-1.pooler.supabase.com:5432/postgres?sslmode=require", "margin", "Supabase"),
    ("postgresql://margin:pw@db:5432/margin", "", ""), ("sqlite:///data/margin.db", "", ""),
    ("postgresql://u:pw@supabase.com.example.org/x", "", "")])
def test_a_hosted_database_is_named_and_kept_apart(monkeypatch, url, schema, storage):
    from app.config import Settings
    monkeypatch.delenv("MARGIN_DATABASE_SCHEMA", raising=False)  # set when the suite itself runs in its own schema
    s = Settings(database_url=url)
    assert (s.schema, s.storage_name) == (schema, storage)


POOLER = "postgresql://postgres.abc:{}@aws-0-eu-central-1.pooler.supabase.com:5432/postgres"


@pytest.mark.parametrize("url", [POOLER.format("[YOUR-PASSWORD]"), f'  "{POOLER.format("old")}" ', POOLER.format("p@ss/word")])
def test_the_password_can_be_given_on_its_own(url):
    """Pasted as Supabase hands it out: nobody has to edit an address, and no character in a password can break it."""
    from sqlalchemy.engine import make_url
    from app.config import Settings
    s = Settings(database_url=url, database_password=" a@b#c/d:e% \n")
    u = make_url(s.database_url)
    assert (u.username, u.password, u.host, u.port) == ("postgres.abc", "a@b#c/d:e%", "aws-0-eu-central-1.pooler.supabase.com", 5432)
    assert s.database_problem == "" and s.schema and s.storage_name == "Supabase"


@pytest.mark.parametrize("url, says", [
    (POOLER.format("[YOUR-PASSWORD]"), "password is missing"), (POOLER.format("secretpw").replace("5432", "6543"), "transaction pooler"),
    ("postgresql://postgres:secretpw@db.abc.supabase.co:5432/postgres", "direct address"), ("not an address", "isn't a database address"),
    ("postgresql://u:secretpw@127.0.0.1:1/x", "could not be reached")])
def test_a_wrong_address_is_explained_without_repeating_it(monkeypatch, capsys, url, says):
    from app.config import Settings
    from app.services import database_ready
    monkeypatch.setattr(database_ready, "get_settings", lambda: Settings(database_url=url))
    assert database_ready.main(tries=2, pause=0) == 1
    out = capsys.readouterr().out
    assert says in out and "secretpw" not in out and "abc" not in out


def test_a_refused_password_is_tried_only_once(monkeypatch, capsys):
    from sqlalchemy.exc import OperationalError
    from app.config import Settings
    from app.services import database_ready
    tried = []

    def refuse(*a, **k):
        tried.append(1)
        raise OperationalError("connect", {}, Exception('FATAL: password authentication failed for user "postgres"'))
    monkeypatch.setattr(database_ready, "create_engine", refuse)
    monkeypatch.setattr(database_ready, "get_settings", lambda: Settings(database_url=POOLER.format("pw")))
    assert database_ready.main(pause=0) == 1 and len(tried) == 1 and "refused" in capsys.readouterr().out
