"""Notes shown while the report is still being written, and the rules that keep empty notes out of it."""
import asyncio
import json
import re
import threading
import time
from types import SimpleNamespace

import pytest

from app.analysis.engine import finish, run_review
from app.analysis.live import LiveNotes, finished_part, passage_in_hand, started_change
from app.analysis.modes import MODES
from app.analysis.prompts import SYSTEM_CORE
from app.analysis.schema import HALVES, ReviewReport
from app.analysis.text_stats import analyze
from app.llm.base import LLMResult, LLMUnavailable

from .conftest import make_user

TEXT = ("My grandmother measures rice with the first knuckle of her finger. I did many different tasks in her kitchen.\n\n"
        "Then I cooked forty-two pots of rice to test the rule. It taught me a lot. I dont use a cup anymore.")
REPORT = {
    "changes": [{"quote": "It taught me a lot.", "problem": "P2 names a lesson without saying what it was.", "fix": "In P2, replace 'It taught me a lot' with what the forty-two pots showed.",
                 "priority": "critical", "source_ids": []}],
    "line_comments": [{"quote": "I did many different tasks in her kitchen.", "observation": "This sentence is vague about the tasks.", "effect": "The reader sees nothing.",
                       "suggestion": "I performed various tasks in her kitchen.", "question": "", "priority": "important"},
                      {"quote": "My grandmother measures rice with the first knuckle of her finger.", "observation": "This is a vivid opening image.", "effect": "It grounds the reader.",
                       "suggestion": "My grandmother measures rice with the first knuckle of a finger.", "question": "", "priority": "optional"}],
    "corrections": [],
    "strengths": [{"quote": "forty-two pots of rice", "point": "The exact number shows how seriously you took the test."}],
    "readiness": {"explanation": "The middle needs the lesson itself, not a mention of it.", "level": "needs_revision"},
    "verdict": "This essay is about testing a family rule by experiment, and its numbers are its best feature.",
    "analyses": {d: {"assessment": "P1 opens on a concrete gesture.", "score": 3} for d in MODES["comprehensive"]["dims"]},
}
ESSAY = SimpleNamespace(category="personal_statement", essay_type="personal_statement", word_limit=650, institution="", prompt="", intended_major="", context="", research_notes="")


def test_finished_part_never_includes_a_half_written_note():
    raw = json.dumps(REPORT)
    seen = []
    for i in range(len(raw) + 1):
        part = finished_part(raw[:i])
        for k, v in part.items():  # whatever is returned is a true prefix of the finished report
            if isinstance(v, list):
                assert v == REPORT[k][:len(v)]
        seen.append(sum(len(part.get(k, [])) for k in ("changes", "line_comments", "strengths")))
    assert seen == sorted(seen) and seen[0] == 0 and seen[-1] == 4
    assert finished_part(raw) == REPORT
    assert finished_part('{"changes": [{"quote": "a \\"quoted} [word", "fix": "') == {} and finished_part("]") == {} and finished_part("") == {}


def test_passage_in_hand_points_at_the_last_copied_passage():
    raw = json.dumps(REPORT)
    at = passage_in_hand(raw[:raw.index("vague about")], TEXT)
    assert TEXT[at["start"]:at["end"]] == "I did many different tasks in her kitchen."
    assert passage_in_hand('{"changes": [{"quote": "It taug', TEXT) is None
    assert passage_in_hand('{"changes": [{"quote": "words the student never wrote"', TEXT) is None


def _finish(**changes):
    return finish(ReviewReport.model_validate(REPORT | changes), TEXT, set(), "", MODES["comprehensive"], analyze(TEXT)["mechanics"])


def test_each_problem_carries_its_fix_and_its_place():
    out, _ = _finish()
    issue, step = out["weaknesses"][0], out["recommendations"][0]
    assert issue["quote_ref"] == step["quote_ref"] and step["action"].startswith("In P2") and step["priority"] == issue["priority"] == "critical"
    assert [a["dimension"] for a in out["analyses"]] == MODES["comprehensive"]["dims"] and len(out["scores"]) == len(MODES["comprehensive"]["dims"])


def test_empty_rewrites_become_questions_and_praise_becomes_a_strength():
    out, st = _finish()
    assert len(out["line_comments"]) == 1
    vague = out["line_comments"][0]
    assert vague["suggestion"] == "" and "I did many different tasks in her kitchen" in vague["question"]  # synonyms add nothing
    assert st["praise_moved"] == 1 and any("vivid opening image" in s["point"] for s in out["strengths"])


def test_fallback_questions_are_never_repeated():
    same = [{"quote": q, "observation": "This sentence is vague.", "effect": "It tells the reader nothing.", "suggestion": "", "question": "", "priority": "important"}
            | {"suggestion": s} for q, s in (("I did many different tasks in her kitchen.", "I performed various tasks in her kitchen."), ("It taught me a lot.", "It taught me much."),
                                             ("I dont use a cup anymore.", "I no longer use a cup now."), ("Then I cooked forty-two pots of rice to test the rule.", "Next I cooked forty-two pots of rice to test the rule."))]
    out, _ = _finish(line_comments=same)
    qs = [c["question"] for c in out["line_comments"] if c["question"]]
    assert len(qs) == 3 == len(set(qs)) and len({q.replace(c["quote"].rstrip("."), "") for q, c in zip(qs, out["line_comments"])}) == 3


def test_next_steps_may_propose_wording_but_not_new_facts():
    change = REPORT["changes"][0]
    ok, _ = _finish(changes=[change | {"fix": "In P2, cut the sentence and open the next one with 'forty-two pots of rice taught me the rule'."}])
    assert len(ok["recommendations"]) == 1
    bad, st = _finish(changes=[change | {"fix": "In P2, add the moment 'my uncle Rafael burned his hand on the stove'."}])
    assert bad["recommendations"] == [] and st["misquotes_dropped"] == 1


def test_a_fix_that_only_repeats_the_sentence_is_not_shown():
    lesson = REPORT["changes"][0]
    out, st = _finish(changes=[lesson, lesson | {"quote": "Then I cooked forty-two pots of rice to test the rule.", "problem": "This sentence is passive.",
                                                 "fix": "Then I cooked forty-two pots of rice, to test the rule."}])
    assert len(out["weaknesses"]) == len(out["recommendations"]) == 1 and out["weaknesses"][0]["quote"] == lesson["quote"]
    out, _ = _finish(changes=[lesson | {"quote": "Then I cooked forty-two pots of rice to test the rule.", "problem": "The purpose arrives last.", "fix": "To test the rule I cooked forty-two pots of rice."}])
    assert out["recommendations"][0]["action"] == "Rewrite the sentence, for example: “To test the rule I cooked forty-two pots of rice.”"


class Slow:
    """Writes the report in pieces and waits until the test has looked at what the student sees."""
    name = "slow"

    def __init__(self, after=None):
        self.look, self.go, self.after = threading.Event(), threading.Event(), after

    async def generate(self, system, user, on_text=None, **kw):
        raw = json.dumps(REPORT)
        cut = raw.index('"corrections"')
        for i in range(0, cut, 50):
            await on_text(raw[:i])
        await on_text(raw[:cut])
        self.look.set()
        while not self.go.is_set():
            await asyncio.sleep(0.01)
        if self.after:
            raise self.after
        return LLMResult(text=raw, model="fake:1", prompt_tokens=10, output_tokens=20, duration_ms=5)

    async def health(self):
        return {"ok": True, "models": ["fake:1"]}


def _start(client, monkeypatch, provider):
    from app.llm import registry
    monkeypatch.setattr(registry, "_provider", provider)
    h = make_user(client)
    html = "".join(f"<p>{p}</p>" for p in TEXT.split("\n\n"))
    e = client.post("/api/essays", json={"title": "Rice", "content_html": html}, headers=h).json()
    rid = client.post(f"/api/essays/{e['id']}/reviews", json={"mode": "comprehensive"}, headers=h).json()["id"]
    assert provider.look.wait(10)
    return h, rid


def _end(client, rid, h):
    for _ in range(200):
        r = client.get(f"/api/reviews/{rid}", headers=h).json()
        if r["status"] not in ("queued", "running"):
            return r
        asyncio.run(asyncio.sleep(0.02))
    raise AssertionError("review did not finish")


def test_student_sees_checked_notes_while_the_review_runs(client, monkeypatch):
    p = Slow()
    h, rid = _start(client, monkeypatch, p)
    r = client.get(f"/api/reviews/{rid}", headers=h).json()
    assert r["status"] == "running" and r["result"]["partial"] and "verdict" not in r["result"]
    assert r["result"]["weaknesses"][0]["quote_ref"] and r["result"]["recommendations"] and len(r["result"]["line_comments"]) == 1
    assert [c["corrected"] for c in r["result"]["corrections"]] == ["don't"]  # found by rule, before the model wrote anything
    assert client.get(f"/api/reviews/{rid}", headers=make_user(client)).status_code == 404  # private while running, too
    p.go.set()
    done = _end(client, rid, h)
    assert done["status"] == "completed" and "partial" not in done["result"] and done["result"]["verdict"]


def test_notes_of_an_unfinished_review_are_not_kept(client, monkeypatch):
    p = Slow(after=LLMUnavailable("The local model stopped while it was answering. Please try again."))
    h, rid = _start(client, monkeypatch, p)
    p.go.set()
    done = _end(client, rid, h)
    assert done["status"] == "failed" and done["result"] is None


def test_live_notes_match_the_finished_report(monkeypatch):
    """What a student reads early must still be there, unchanged, at the end."""
    from app.llm import registry
    p = Slow()
    p.go.set()
    monkeypatch.setattr(registry, "_provider", p)
    seen = []

    async def live(notes):
        seen.append(notes)
    out = asyncio.run(run_review(essay=ESSAY, text=TEXT, mode="comprehensive", model="fake:1", live=live))
    for k in ("weaknesses", "line_comments", "recommendations"):
        assert seen[-1][k] == out["result"][k]
    assert any(s.get("focus") for s in seen)


class Quick:
    """Records what the model is asked, and answers a real review with REPORT."""
    def __init__(self, hold=None):
        self.seen, self.hold = [], hold

    async def generate(self, system, user, on_text=None, options=None, **kw):
        ahead = (options or {}).get("num_predict") == 1
        self.seen.append(("ahead" if ahead else "review", system, user))
        if ahead and self.hold:
            try:
                while not self.hold.is_set():
                    await asyncio.sleep(0.01)
            except asyncio.CancelledError:
                self.seen.append(("stopped", "", ""))
                raise
            self.seen.append(("read", "", ""))
        return LLMResult(text=json.dumps(REPORT), model="fake", prompt_tokens=1, output_tokens=1, duration_ms=1)


def _essay(client, h, text=TEXT):
    return client.post("/api/essays", json={"title": "Rice", "content_html": "".join(f"<p>{p}</p>" for p in text.split("\n\n"))}, headers=h).json()["id"]


def _wait(check):
    for _ in range(300):
        if check():
            return
        time.sleep(0.02)
    raise AssertionError("timed out")


@pytest.fixture
def quick(client, monkeypatch):
    from app.llm import registry
    from app.services import queue
    from app.db import SessionLocal
    from app.models import Review
    with SessionLocal() as db:  # reviews other tests left behind would count as "busy"
        db.query(Review).filter(Review.status.in_(["queued", "running"])).update({"status": "failed"})
        db.commit()
    p = Quick(threading.Event())
    monkeypatch.setattr(registry, "_provider", p)
    monkeypatch.setattr(queue, "_warm_at", -1e9)
    monkeypatch.setattr(queue, "_ahead", None)
    return p


def test_the_model_reads_ahead_exactly_what_the_review_will_ask(client, quick):
    h = make_user(client)
    e = _essay(client, h)
    body = {"essay_id": e, "mode": "comprehensive"}
    assert client.post("/api/reviews/warm-up", json=body).status_code == 401
    assert client.post("/api/reviews/warm-up", json=body, headers=make_user(client)).status_code == 404  # not someone else's essay
    for _ in range(3):
        assert client.post("/api/reviews/warm-up", json=body, headers=h).status_code == 202
    _wait(lambda: quick.seen)
    rid = client.post(f"/api/essays/{e}/reviews", json={"mode": "comprehensive"}, headers=h).json()["id"]
    time.sleep(0.1)
    assert [k for k, *_ in quick.seen] == ["ahead"]  # the review waits for the reading instead of starting over beside it
    quick.hold.set()
    assert _end(client, rid, h)["status"] == "completed"
    assert [k for k, *_ in quick.seen] == ["ahead", "read", "review"]
    assert quick.seen[0][1:] == quick.seen[2][1:]  # word for word the same prompt, otherwise it would not save anything


def test_reading_ahead_gives_way_to_another_review(client, quick):
    h, other = make_user(client), make_user(client)
    client.post("/api/reviews/warm-up", json={"essay_id": _essay(client, h), "mode": "comprehensive"}, headers=h)
    _wait(lambda: quick.seen)
    rid = client.post(f"/api/essays/{_essay(client, other, TEXT + ' The pot is dented.')}/reviews", json={"mode": "comprehensive"}, headers=other).json()["id"]
    assert _end(client, rid, other)["status"] == "completed"
    assert [k for k, *_ in quick.seen] == ["ahead", "stopped", "review"]


def test_an_essay_is_not_read_ahead_on_someone_elses_machine(client, quick, monkeypatch):
    monkeypatch.setattr("app.llm.registry.inference_is_local", lambda *a: False)
    h = make_user(client)
    quick.hold.set()
    client.post("/api/reviews/warm-up", json={"essay_id": _essay(client, h), "mode": "comprehensive"}, headers=h)
    _wait(lambda: quick.seen)
    assert quick.seen[0][1:] == (SYSTEM_CORE, "")  # the model is loaded, but no essay text is sent


class Two:
    """A model that writes both halves of a report at the same time. Neither goes on before the other has begun."""
    def __init__(self, first_tries=()):
        self.asked, self.begun, self.first_tries, self.stopped = [], [], dict(first_tries), []
        self.plenty = True

    def two_at_once(self):
        return self.plenty

    async def generate(self, system, user, json_schema=None, on_text=None, on_progress=None, **kw):
        fields = tuple(json_schema["properties"])
        n = next((i for i, h in enumerate(HALVES) if fields[0] in h), 0) if len(fields) < len(REPORT) else None
        self.asked.append((n, system, user, fields))
        text = json.dumps({k: REPORT[k] for k in fields if k in REPORT})
        bad = self.first_tries.pop(n, None)
        if n is not None:
            self.begun.append(n)
            while len(set(self.begun)) < 2:
                await asyncio.sleep(0.001)
        try:
            for i in (*range(0, len(text), 40), len(text)):
                await on_text(text[:i])
                await on_progress(i)
                await asyncio.sleep(0)
            if isinstance(bad, Exception):
                raise bad
            if isinstance(bad, LLMResult):
                return bad
            if bad == "slow":
                await asyncio.sleep(60)
        except asyncio.CancelledError:
            self.stopped.append(n)
            raise
        return LLMResult(text=bad or text, model="fake", prompt_tokens=100, output_tokens=10, duration_ms=5)


def _two(monkeypatch, p, **kw):
    monkeypatch.setattr("app.analysis.engine.get_provider", lambda: p)
    seen, told = [], []

    async def live(notes):
        seen.append(notes)

    async def progress(line):
        told.append(line)

    async def library(mode, essay, text):
        return [{"id": "S1", "title": "A Book", "author": "", "section": "", "text": "Passage from a book.", "rights": "licensed"}], []
    out = asyncio.run(run_review(essay=ESSAY, text=TEXT, mode="comprehensive", model="fake", retrieve=library, live=live, progress=progress))
    return out, seen, told


def test_two_halves_written_at_once_make_the_same_report(monkeypatch):
    p = Two()
    out, seen, told = _two(monkeypatch, p)
    assert [n for n, *_ in p.asked] == [0, 1] and set(p.asked[0][3]) | set(p.asked[1][3]) >= set(REPORT) and not set(p.asked[0][3]) & set(p.asked[1][3])
    assert p.asked[1][3][-2:] == ("readiness", "verdict")  # judged by dimension first
    assert "Passage from a book." in p.asked[0][2] and "Passage from a book." not in p.asked[1][2]  # only the advice cites books
    assert p.asked[0][1] == p.asked[1][1] and all("the full JSON review" not in user for _, _, user, _ in p.asked)
    assert (out["prompt_tokens"], out["output_tokens"], len(out["validation"]["timings"]["llm_calls"])) == (200, 20, 2)
    for k in ("weaknesses", "line_comments", "recommendations", "strengths"):
        assert seen[-1][k] == out["result"][k] and out["result"][k]
    assert any(s["strengths"] and not s["weaknesses"] or s["weaknesses"] and not s["strengths"] for s in seen)  # neither waits for the other
    shares = [int(line.split("roughly ")[1].split("%")[0]) for line in told if "roughly" in line]
    assert shares == sorted(shares) and shares[-1] > shares[0]

    p.plenty, p.asked = False, []
    once, _, _ = _two(monkeypatch, p)
    assert [n for n, *_ in p.asked] == [None] and "the full JSON review" in p.asked[0][2]
    assert once["result"] == out["result"]


def test_only_the_half_that_failed_is_written_again(monkeypatch):
    p = Two({0: '{"changes": [], "line_comments": [], "corrections": []}'})
    out, seen, told = _two(monkeypatch, p)
    assert sorted(n for n, *_ in p.asked) == [0, 0, 1] and out["result"]["weaknesses"] and any("retrying" in line for line in told)
    at = next(i for i, s in enumerate(seen) if s["weaknesses"])
    assert any(not s["weaknesses"] for s in seen[at:]) and seen[-1]["weaknesses"]  # its notes went and came back


def test_a_half_that_got_stuck_is_used_only_if_nothing_is_missing(monkeypatch):
    whole = json.dumps({k: REPORT[k] for k in HALVES[0]})
    p = Two({0: LLMResult(text=whole, model="fake", prompt_tokens=1, output_tokens=1, duration_ms=1, raw={"done_reason": "stuck"})})
    out, _, _ = _two(monkeypatch, p)
    assert sorted(n for n, *_ in p.asked) == [0, 1] and out["result"]["weaknesses"] and out["result"]["verdict"]
    assert "stuck" in [c["ended"] for c in out["validation"]["timings"]["llm_calls"]]

    p = Two({1: LLMResult(text=json.dumps({"strengths": REPORT["strengths"]}), model="fake", prompt_tokens=1, output_tokens=1, duration_ms=1, raw={"done_reason": "stuck"})})
    out, _, told = _two(monkeypatch, p)
    assert sorted(n for n, *_ in p.asked) == [0, 1, 1] and out["result"]["verdict"] and any("retrying" in line for line in told)


def test_the_instructions_name_every_field_in_the_order_of_the_form():
    """Where they differ the model hesitates; a hosted one wrote blanks there instead of going on."""
    from app.analysis.schema import ollama_schema
    form = ollama_schema(MODES["comprehensive"], include_prompt=False)["properties"]
    told = {m.group(1): m.group(2) for m in re.finditer(r"^- (\w+): (.*)$", SYSTEM_CORE, re.M)}
    assert [k for k in told if k in form] == list(form)
    for k in ("changes", "line_comments", "corrections", "strengths"):
        assert re.findall(r"(?:^|[.;] )(\w+) = ", told[k]) == list(form[k]["items"]["properties"]), k


def test_when_one_half_fails_for_good_the_other_stops(monkeypatch):
    p = Two({0: LLMUnavailable("The AI service is busy."), 1: "slow"})
    with pytest.raises(LLMUnavailable):
        _two(monkeypatch, p)
    assert p.stopped == [1]


def test_a_problem_appears_before_its_fix_is_written():
    change = REPORT["changes"][0]
    raw = '{"changes": [' + json.dumps({k: change[k] for k in ("quote", "problem", "priority", "fix")})
    cut = raw.index('"fix"')
    assert started_change(raw[:cut - 30]) is None
    assert started_change(raw[:cut + 20]) == {"quote": change["quote"], "problem": change["problem"], "priority": "critical", "fix": ""}
    assert started_change(raw) is None  # finished: finished_part() has it now
    seen = []

    async def publish(notes):
        seen.append(notes)

    async def go():
        live = LiveNotes(publish, lambda rep: finish(rep, TEXT, set(), "", MODES["comprehensive"], [])[0], TEXT)
        for i in range(0, len(raw) + 1, 5):
            await live(raw[:i])
        await live(raw + "]")
    asyncio.run(go())
    steps = [(len(s["weaknesses"]), len(s["recommendations"])) for s in seen]
    assert steps[0] == (0, 0) and seen[0]["focus"] and (1, 0) in steps and steps[-1] == (1, 1)
