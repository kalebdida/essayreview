"""Failure handling: a failed review is never shown as a success, never costs quota, never touches the essay,
never leaks essay text into admin logs, and can be retried."""
import asyncio
import io
import json

from app.llm.base import LLMResult, LLMUnavailable

from .conftest import make_user

ESSAY = ("<p>My grandmother measures rice with the first knuckle of her finger, and for eleven years I believed this was a law of physics.</p>"
         "<p>Then I tested it with forty-two pots of rice in ninth-grade chemistry and learned the rule was local to her pot, not universal.</p>")
GOOD = {"verdict": "A concrete, funny draft whose ending summarises the lesson instead of showing it.",
        "readiness": {"level": "needs_revision", "explanation": "The ending needs one concrete beat."},
        "strengths": [{"point": "P1's knuckle detail makes the grandmother specific.", "quote": "measures rice with the first knuckle of her finger"}],
        "weaknesses": [], "analyses": [], "corrections": [],
        "line_comments": [{"quote": "learned the rule was local to her pot, not universal.", "observation": "P2 states the insight directly in one clause.",
                           "effect": "The reader is told the lesson right after the experiment, so it lands quickly but flatly.", "suggestion": "", "question": "What did you do with the forty-two results?", "priority": "important"}],
        "recommendations": [{"action": "In P2, show one result from the forty-two pots before stating 'the rule was local'.", "priority": "important"}]}


def install(monkeypatch, responses):
    """responses: list of LLMResult | Exception, consumed per call."""
    from app.llm import registry
    calls = []

    class Fake:
        async def generate(self, system, user, **kw):
            calls.append({"user": user, **kw})
            r = responses[min(len(calls) - 1, len(responses) - 1)]
            if isinstance(r, Exception):
                raise r
            return r

        async def health(self):
            return {"ok": True, "models": ["fake:1"]}
    monkeypatch.setattr(registry, "_provider", Fake())
    return calls


def res(payload, done_reason="stop"):
    text = payload if isinstance(payload, str) else json.dumps(payload)
    return LLMResult(text=text, model="fake:1", prompt_tokens=10, output_tokens=20, duration_ms=5, raw={"done_reason": done_reason})


def run(client, h, mode="line_by_line"):
    e = client.post("/api/essays", json={"title": "Rice", "content_html": ESSAY}, headers=h).json()
    r = client.post(f"/api/essays/{e['id']}/reviews", json={"mode": mode}, headers=h)
    assert r.status_code == 200, r.text
    rid = r.json()["id"]
    for _ in range(200):
        d = client.get(f"/api/reviews/{rid}", headers=h).json()
        if d["status"] in ("completed", "failed", "cancelled"):
            return e, d
        asyncio.run(asyncio.sleep(0.03))
    raise AssertionError("review did not finish")


def quota_used(client, h):
    return client.get("/api/me/dashboard", headers=h).json()["usage"]["used"]


def test_model_unavailable_fails_cleanly(client, monkeypatch):
    h = make_user(client)
    install(monkeypatch, [LLMUnavailable("Ollama is not running at http://127.0.0.1:11434. Start it with `ollama serve`.")])
    e, d = run(client, h)
    assert d["status"] == "failed" and "ollama serve" in d["error"] and d["result"] is None
    assert client.get(f"/api/essays/{e['id']}", headers=h).json()["content_html"] == e["content_html"]
    assert quota_used(client, h) == 0


def test_malformed_json_twice_fails_without_echoing_output(client, monkeypatch):
    h = make_user(client)
    leak = "{\"verdict\": \"My grandmother measures rice with the first knuckle of her finger\", \"oops\": "
    calls = install(monkeypatch, [res(leak), res(leak)])
    _, d = run(client, h)
    assert d["status"] == "failed" and len(calls) == 2
    assert "grandmother" not in d["error"] and "run the review again" in d["error"]
    assert quota_used(client, h) == 0


def test_invalid_schema_then_valid_retry_succeeds(client, monkeypatch):
    h = make_user(client)
    calls = install(monkeypatch, [res({"verdict": "ok"}), res(GOOD)])
    _, d = run(client, h)
    assert d["status"] == "completed" and len(calls) == 2 and calls[1]["options"]["temperature"] == 0.1


def test_truncated_output_is_retried_with_a_brevity_instruction(client, monkeypatch):
    h = make_user(client)
    calls = install(monkeypatch, [res(GOOD, done_reason="length"), res(GOOD)])
    _, d = run(client, h)
    assert d["status"] == "completed" and "Be brief" in calls[1]["user"] and "Be brief" not in calls[0]["user"]


def test_degenerate_report_is_never_shown_as_success(client, monkeypatch):
    h = make_user(client)
    install(monkeypatch, [res(dict(GOOD, verdict="Perfect."))])
    _, d = run(client, h)
    assert d["status"] == "failed" and d["result"] is None


def test_unexpected_error_is_redacted_in_admin_log(client, monkeypatch):
    admin = make_user(client, admin=True)
    h = make_user(client)
    install(monkeypatch, [RuntimeError("boom near: My grandmother measures rice with the first knuckle of her finger, and for eleven years")])
    _, d = run(client, h)
    assert d["status"] == "failed" and "grandmother" not in d["error"]
    logs = client.get("/api/admin/errors", headers=admin).json()
    mine = [x for x in logs if x["where"] == f"review:{d['id']}"]
    assert mine and "grandmother" not in mine[0]["message"] and "grandmother" not in (mine[0]["detail"] or "")
    assert "[essay text removed]" in mine[0]["message"]


def test_retrieval_failure_does_not_fail_the_review(monkeypatch):
    from types import SimpleNamespace

    from app.analysis.engine import run_review
    install(monkeypatch, [res(GOOD)])

    async def broken(mode, essay, text):
        raise ConnectionError("vector store down")
    essay = SimpleNamespace(category="personal_statement", essay_type="personal_statement", word_limit=650, institution="", prompt="",
                            intended_major="", context="", research_notes="")
    text = "My grandmother measures rice with the first knuckle of her finger.\n\nThen I tested it with forty-two pots of rice and learned the rule was local to her pot, not universal."
    out = asyncio.run(run_review(essay=essay, text=text, mode="line_by_line", model="fake:1", retrieve=broken))
    assert out["validation"]["retrieval_error"] == "ConnectionError" and out["result"]["verdict"]


def test_long_essays_get_a_context_window_that_fits():
    from app.analysis.engine import _context_options
    assert _context_options("s" * 6000, "u" * 3000) == {}
    opts = _context_options("s" * 9000, "word " * 6000)
    assert opts["num_ctx"] >= (9000 + 30000) // 3 + 3072 and opts["num_ctx"] % 2048 == 0


def test_short_and_empty_essays_are_rejected_before_queueing(client):
    h = make_user(client)
    e = client.post("/api/essays", json={"title": "x", "content_html": "<p>Too short.</p>"}, headers=h).json()
    r = client.post(f"/api/essays/{e['id']}/reviews", json={"mode": "grammar"}, headers=h)
    assert r.status_code == 422 and quota_used(client, h) == 0


def test_bad_uploads_are_rejected_with_a_clear_message(client):
    h = make_user(client)
    r = client.post("/api/essays/upload-text", files={"file": ("draft.docx", io.BytesIO(b"not really a zip"), "application/octet-stream")}, headers=h)
    assert r.status_code == 422 and "couldn't read" in r.json()["detail"]
    r = client.post("/api/essays/upload-text", files={"file": ("draft.txt", io.BytesIO(b"   \n\n  "), "text/plain")}, headers=h)
    assert r.status_code == 422 and "No text" in r.json()["detail"]
    r = client.post("/api/essays/upload-text", files={"file": ("draft.exe", io.BytesIO(b"MZ"), "application/octet-stream")}, headers=h)
    assert r.status_code == 415


def test_progress_reports_tokens_share_and_time_left(monkeypatch):
    from types import SimpleNamespace

    from app.analysis.engine import expected_output_tokens, run_review
    from app.analysis.modes import MODES
    from app.llm import registry
    seen = []

    class Fake:
        async def generate(self, system, user, on_progress=None, **kw):
            for n in (40, 60, 120, 200):  # each line is a save, so a step under five points is not told
                await on_progress(n)
            return res(GOOD)
    monkeypatch.setattr(registry, "_provider", Fake())

    async def progress(msg):
        seen.append(msg)
    essay = SimpleNamespace(category="personal_statement", essay_type="personal_statement", word_limit=650, institution="", prompt="",
                            intended_major="", context="", research_notes="")
    text = "My grandmother measures rice with the first knuckle of her finger.\n\nThen I tested it with forty-two pots of rice and learned the rule was local to her pot, not universal."
    asyncio.run(run_review(essay=essay, text=text, mode="line_by_line", model="fake:1", progress=progress))
    writing = [m for m in seen if m.startswith("Writing the report")]
    assert len(writing) == 3 and "(200 tokens)" in writing[-1] and "left" in writing[-1]
    assert expected_output_tokens(MODES["comprehensive"]) > expected_output_tokens(MODES["opening_ending"])


def test_request_limit_counts_students_not_their_shared_address(client, monkeypatch):
    from app import main
    a, b = make_user(client), make_user(client)
    monkeypatch.setattr(main.settings, "env", "development")
    monkeypatch.setattr(main.settings, "rate_limit_per_minute", 5)
    main._hits.clear()
    try:
        assert [client.get("/api/auth/me", headers=a).status_code for _ in range(6)] == [200] * 5 + [429]
        assert client.get("/api/auth/me", headers=b).status_code == 200  # same address, another student
        assert [client.get("/api/auth/me", headers={"Authorization": f"Bearer made-up-{i}"}).status_code for i in range(6)][-1] == 429  # invented tokens share the address's limit
    finally:
        main._hits.clear()
