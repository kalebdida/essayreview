"""Notes shown while the report is still being written, and the rules that keep empty notes out of it."""
import asyncio
import json
import re
import threading
import time
from types import SimpleNamespace

import pytest

from app.analysis.engine import add_first_step, finish, run_review
from app.analysis.live import LiveNotes, finished_part, passage_in_hand, started_change
from app.analysis.modes import MODES
from app.analysis.prompts import JOB_FIELDS, SYSTEM_CORE, _core, build_part
from app.analysis.schema import PARTS, ReviewReport, part_schemas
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
    out, _ = _finish(line_comments=same, changes=[REPORT["changes"][0] | {"quote": "My grandmother measures rice with the first knuckle of her finger."}])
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
    _wait(lambda: client.get(f"/api/reviews/{rid}", headers=h).json()["result"]["weaknesses"])  # notes that come close together are saved together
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


ASKED = {"quote": "I did many different tasks in her kitchen.", "observation": "You name many tasks but not one of them.", "effect": "The reader sees nothing.",
         "priority": "important", "question": "Which task in her kitchen do you remember best?"}
TIGHTER = {"quote": "Then I cooked forty-two pots of rice to test the rule.", "observation": "'Then' adds nothing: the order is clear.",
           "effect": "The sentence starts late.", "priority": "important", "suggestion": "I cooked forty-two pots of rice to test the rule."}


class Several:
    """A model that writes the parts of a report at the same time. None goes on before all have begun."""
    WRITES = {"ask": {"line_comments": [ASKED]}, "tighten": {"line_comments": [TIGHTER]}}

    def __init__(self, first_tries=(), always=()):
        self.asked, self.begun, self.first_tries, self.always, self.stopped = [], set(), dict(first_tries), dict(always), []
        self.plenty = True

    def in_parts(self):
        return self.plenty

    def _job(self, system, fields):
        if len(fields) >= len(REPORT):
            return ""
        if fields == ("line_comments",):
            return next((j for j in ("ask", "tighten") if JOB_FIELDS[j]["line_comments"] in system), "line_comments")
        return next(j for j, own in PARTS.items() if fields[0] in own)

    async def generate(self, system, user, json_schema=None, on_text=None, on_progress=None, **kw):
        fields = tuple(json_schema["properties"])
        job = self._job(system, fields)
        self.asked.append((job, system, user, fields))
        text = json.dumps(self.WRITES.get(job) or {k: REPORT[k] for k in fields if k in REPORT})
        bad = self.first_tries.pop(job, None) or self.always.get(job)
        self.begun.add(job)
        while job and len(self.begun) < 5:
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
            self.stopped.append(job)
            raise
        return LLMResult(text=bad or text, model="fake", prompt_tokens=100, output_tokens=10, duration_ms=5)


def _several(monkeypatch, p, **kw):
    monkeypatch.setattr("app.analysis.engine.get_provider", lambda: p)
    seen, told = [], []

    async def live(notes):
        seen.append(notes)

    async def progress(line):
        told.append(line)

    async def library(mode, essay, text):
        while p.plenty and not {"ask", "tighten", "keep"} <= p.begun:  # the parts that need nothing from it don't wait for it
            await asyncio.sleep(0.001)
        return [{"id": "S1", "title": "A Book", "author": "", "section": "", "text": "Passage from a book.", "rights": "licensed"}], []

    async def review():
        return await asyncio.wait_for(run_review(essay=ESSAY, text=TEXT, mode="comprehensive", model="fake", retrieve=library, live=live, progress=progress), 10)
    return asyncio.run(review()), seen, told


def test_parts_written_at_once_make_one_report(monkeypatch):
    p = Several()
    out, seen, told = _several(monkeypatch, p)
    by = {job: (system, user, fields) for job, system, user, fields in p.asked}
    assert list(by) == ["ask", "tighten", "keep", "changes", "judge"] and {f for *_, fields in p.asked for f in fields} >= set(REPORT)
    assert by["judge"][2] == ("analyses", "readiness", "verdict")  # judged by dimension first
    assert [job for job in by if "Passage from a book." in by[job][1]] == ["changes"]  # only the main advice cites books
    assert all(len(system) < 0.8 * len(SYSTEM_CORE) and "the full JSON review" not in user for system, user, _ in by.values())  # each knows only its own job
    assert (out["prompt_tokens"], out["output_tokens"], len(out["validation"]["timings"]["llm_calls"])) == (500, 50, 5)
    result = out["result"]
    assert [c["kind"] for c in result["line_comments"]] == ["ask", "tighten"] and result["verdict"] and result["scores"] and "missing" not in out["validation"]
    for k in ("weaknesses", "line_comments", "recommendations", "strengths"):
        assert seen[-1][k] == result[k] and result[k]
    assert any(s["strengths"] and not s["weaknesses"] or s["weaknesses"] and not s["strengths"] for s in seen)  # none waits for the others
    shares = [int(line.split("roughly ")[1].split("%")[0]) for line in told if "roughly" in line]
    assert shares == sorted(shares) and shares[-1] > shares[0] and len(shares) <= 20

    p.plenty, p.asked = False, []
    once, _, _ = _several(monkeypatch, p)
    assert [job for job, *_ in p.asked] == [""] and p.asked[0][1].startswith(SYSTEM_CORE) and "the full JSON review" in p.asked[0][2]
    assert all(once["result"][k] == result[k] for k in ("weaknesses", "recommendations", "analyses", "scores", "readiness"))
    step = result["recommendations"][0]["action"]  # the part that sums up can't see the revision plan, so its first step is added
    assert result["verdict"] == f"{once['result']['verdict']} The change that matters most: {step[0].lower()}{step[1:]}"


def test_only_the_part_that_failed_is_written_again(monkeypatch):
    p = Several({"changes": '{"changes": ['})
    out, seen, told = _several(monkeypatch, p)
    assert sorted(j for j, *_ in p.asked) == ["ask", "changes", "changes", "judge", "keep", "tighten"] and out["result"]["weaknesses"]
    assert any("retrying" in line for line in told)
    at = next(i for i, s in enumerate(seen) if s["weaknesses"])
    assert any(not s["weaknesses"] for s in seen[at:]) and seen[-1]["weaknesses"]  # its notes went and came back


def _answer(text, why="stop"):
    return LLMResult(text=text, model="fake", prompt_tokens=1, output_tokens=1, duration_ms=1, raw={"done_reason": why})


def test_a_part_that_got_stuck_is_used_only_if_nothing_is_missing(monkeypatch):
    p = Several({"changes": _answer(json.dumps({"changes": REPORT["changes"]}), "stuck")})
    out, _, _ = _several(monkeypatch, p)
    assert len(p.asked) == 5 and out["result"]["weaknesses"] and "stuck" in [c["ended"] for c in out["validation"]["timings"]["llm_calls"]]

    p = Several({"judge": _answer(json.dumps({"analyses": REPORT["analyses"]}), "stuck")})
    out, _, told = _several(monkeypatch, p)
    assert len(p.asked) == 6 and out["result"]["verdict"] and any("retrying" in line for line in told)


def test_a_review_without_one_of_the_smaller_parts_says_so(monkeypatch):
    for failure in (LLMUnavailable("The AI service is busy."), _answer("not a report")):
        p = Several(always={"tighten": failure})
        out, seen, _ = _several(monkeypatch, p)
        assert out["validation"]["missing"] == ["shorter versions of sentences"] and [c["kind"] for c in out["result"]["line_comments"]] == ["ask"]
        assert [c["kind"] for c in seen[-1]["line_comments"]] == ["ask"] and out["result"]["weaknesses"] and out["result"]["verdict"]


def test_two_notes_on_one_sentence_become_one(monkeypatch):
    lesson = REPORT["changes"][0]["quote"]
    on_the_problem = ASKED | {"quote": lesson, "observation": "You name a lesson but not what it was."}
    first = "My grandmother measures rice with the first knuckle of her finger. "
    shorter = TIGHTER | {"quote": first + ASKED["quote"], "observation": "'many' and 'different' say one thing twice.", "suggestion": first + "I did many tasks in her kitchen."}
    monkeypatch.setitem(Several.WRITES, "ask", {"line_comments": [on_the_problem, ASKED | {"question": "What did you do in her kitchen most often?"}]})
    monkeypatch.setitem(Several.WRITES, "tighten", {"line_comments": [shorter, TIGHTER, TIGHTER | {"quote": lesson, "suggestion": "It taught me."}]})
    out, _, _ = _several(monkeypatch, Several())
    assert [w["question"] for w in out["result"]["weaknesses"]] == [ASKED["question"]]  # the main advice takes over the question about its passage
    assert [(c["kind"], c["quote"]) for c in out["result"]["line_comments"]] == [("ask", ASKED["quote"]), ("tighten", TIGHTER["quote"])]
    assert out["validation"]["notes_merged"] == 2 and out["validation"]["duplicates_dropped"] == 1


def test_a_part_that_only_asks_always_asks(monkeypatch):
    """Its question is dropped when it names something the essay doesn't; then MARGIN asks its own, in the student's words."""
    monkeypatch.setitem(Several.WRITES, "ask", {"line_comments": [ASKED | {"question": "What did your coach say in her kitchen?"}]})
    out, _, _ = _several(monkeypatch, Several())
    note = out["result"]["line_comments"][0]
    assert note["kind"] == "ask" and "coach" not in note["question"] and "I did many different tasks" in note["question"]


def test_an_optional_note_without_its_own_question_goes(monkeypatch):
    """The passage works. MARGIN's standard question in place of the model's own would only make work for the student."""
    monkeypatch.setitem(Several.WRITES, "ask", {"line_comments": [ASKED | {"question": "What did your coach say in her kitchen?", "priority": "optional"}]})
    out, _, _ = _several(monkeypatch, Several())
    assert [c["kind"] for c in out["result"]["line_comments"]] == ["tighten"]


def test_a_question_that_the_essay_answers_is_not_asked(monkeypatch):
    """The model names the words that answer its own question. Only words from elsewhere in the essay count: not the passage itself, nothing made up, no scrap."""
    def notes(already, **more):
        monkeypatch.setitem(Several.WRITES, "ask", {"line_comments": [ASKED | {"already": already} | more]})
        out, _, _ = _several(monkeypatch, Several())
        kept = [c for c in out["result"]["line_comments"] if c["kind"] == "ask"]
        assert not any("already" in c for c in out["result"]["line_comments"])  # it was only for the decision
        return kept, out["validation"].get("answered_already", 0)
    assert notes(TIGHTER["quote"]) == ([], 1)
    for nothing in ("", ASKED["quote"], "tasks in her kitchen", "I washed the rice in the sink.", "of rice"):
        kept, gone = notes(nothing)
        assert [c["question"] for c in kept] == [ASKED["question"]] and not gone, nothing


def test_a_strong_draft_may_need_no_change(monkeypatch):
    """The part that gives the main advice may come back empty: nothing is made up to fill the plan, and the summary says so."""
    monkeypatch.setitem(Several.WRITES, "changes", {"changes": []})
    monkeypatch.setitem(Several.WRITES, "ask", {"line_comments": []})
    monkeypatch.setitem(Several.WRITES, "tighten", {"line_comments": [TIGHTER | {"priority": "optional"}]})
    monkeypatch.setitem(Several.WRITES, "keep", {k: REPORT[k] for k in PARTS["keep"] if k in REPORT} | {"corrections": []})
    judge = {k: REPORT[k] for k in PARTS["judge"] if k in REPORT}

    def verdict(level):
        monkeypatch.setitem(Several.WRITES, "judge", judge | {"readiness": judge["readiness"] | {"level": level}})
        p = Several()
        out, _, _ = _several(monkeypatch, p)
        assert not out["result"]["recommendations"] and [j for j, *_ in p.asked].count("changes") == 1  # asked once: it was an answer
        return out["result"]["verdict"] + " | " + out["result"]["readiness"]["level"]
    assert "Apart from the errors listed under Fixes, nothing in it has to change" in verdict("nearly_ready")  # "I dont use a cup" is one
    revise = verdict("needs_revision")  # its reason says what is still missing, so the summary doesn't say "nothing", but the label follows the notes
    assert "has to change" not in revise and revise.endswith("| nearly_ready") and verdict("not_ready").endswith("| not_ready")
    monkeypatch.setitem(Several.WRITES, "ask", {"line_comments": [ASKED]})  # an important question is still open
    assert "has to change" not in verdict("ready")
    assert verdict("needs_revision").endswith("| needs_revision")
    clean = {"recommendations": [], "corrections": [], "line_comments": [], "readiness": {"level": "ready"}, "verdict": "Your essay is about rice."}
    add_first_step(clean)
    assert clean["verdict"].startswith("Your essay is about rice. Nothing in it has to change.")


def test_the_student_reads_paragraph_names_without_brackets(monkeypatch):
    out, _ = _finish(verdict="Your essay tests a family rule in [P2], and [P1-P2] show how you think about it.",
                     changes=[REPORT["changes"][0] | {"problem": "[P2] names a lesson without saying what it was."}])
    assert out["verdict"].startswith("Your essay tests a family rule in P2, and P1-P2") and out["weaknesses"][0]["point"].startswith("P2 names")


def test_a_sentence_is_not_praised_and_called_vague_in_one_report(monkeypatch):
    """Seen on 2026-12-22: "this specific interaction shows…" and "the interaction feels generic", about the same words."""
    praised = {"quote": ASKED["quote"], "point": "This names the many tasks you did for her."}
    keep = {k: REPORT[k] for k in PARTS["keep"] if k in REPORT}
    monkeypatch.setitem(Several.WRITES, "keep", keep | {"strengths": [praised, *REPORT["strengths"]]})
    out, _, _ = _several(monkeypatch, Several())
    assert [s["quote"] for s in out["result"]["strengths"]] == [s["quote"] for s in REPORT["strengths"]]
    monkeypatch.setitem(Several.WRITES, "keep", keep | {"strengths": [praised]})
    out, _, _ = _several(monkeypatch, Several())
    assert [s["quote"] for s in out["result"]["strengths"]] == [praised["quote"]]  # the only good thing found is still said


def test_what_a_note_calls_slight_is_optional_in_a_draft_that_is_nearly_done():
    change = REPORT["changes"][0] | {"priority": "important", "problem": "P2 ends slightly abruptly."}
    other = {"quote": "I did many different tasks in her kitchen.", "problem": "P1 names many tasks but not one of them.", "fix": "In P1, name the task you remember best.", "priority": "important", "source_ids": []}

    def labels(level):
        out, _ = _finish(changes=[change, other], readiness=REPORT["readiness"] | {"level": level})
        return [(w["quote"], w["priority"]) for w in out["weaknesses"]], [r["priority"] for r in out["recommendations"]]
    assert labels("nearly_ready") == ([(other["quote"], "important"), (change["quote"], "optional")], ["important", "optional"])
    assert labels("needs_revision") == ([(change["quote"], "important"), (other["quote"], "important")], ["important", "important"])


def test_the_best_passage_is_not_asked_to_change_for_a_matter_of_taste(monkeypatch):
    """Praise and an optional complaint about the same words: the complaint goes, with its step of the plan. An important one stays."""
    best = {"quote": "Then I cooked forty-two pots of rice to test the rule.", "point": "The exact number shows how seriously you took the test."}
    keep = {k: REPORT[k] for k in PARTS["keep"] if k in REPORT} | {"strengths": [best, {"quote": "with the first knuckle of her finger", "point": "You can see her hand."}]}
    change = {"quote": "I cooked forty-two pots of rice to test the rule. It taught me a lot.", "problem": "In P2 the test ends a bit suddenly.", "source_ids": [],
              "fix": "In P2, say what the forty-two pots showed before you name the lesson."}
    monkeypatch.setitem(Several.WRITES, "keep", keep)
    monkeypatch.setitem(Several.WRITES, "tighten", {"line_comments": []})

    def report(priority):
        monkeypatch.setitem(Several.WRITES, "changes", {"changes": [change | {"priority": priority}]})
        monkeypatch.setitem(Several.WRITES, "ask", {"line_comments": [ASKED | {"quote": best["quote"], "priority": "optional", "question": "Which of the forty-two pots do you remember best?"}]})
        out, _, _ = _several(monkeypatch, Several())
        r = out["result"]
        return len(r["weaknesses"]), len(r["recommendations"]), len(r["line_comments"]), [s["quote"] for s in r["strengths"]]
    assert report("optional") == (0, 0, 0, [best["quote"], "with the first knuckle of her finger"])
    assert report("important") == (1, 1, 0, ["with the first knuckle of her finger"])


def test_the_revision_plan_is_about_the_essay_not_its_spelling(monkeypatch):
    """Seen on 2026-12-22: "The change that matters most: in P1, change 'their' to 'there'", about an essay whose ending said nothing."""
    apostrophe = {"quote": "I dont use a cup anymore.", "problem": "P2 has a spelling error that distracts from your story.", "fix": "In P2, change 'dont' to 'don't'.", "priority": "critical", "source_ids": []}
    unlisted = apostrophe | {"quote": "I did many different tasks in her kitchen.", "problem": "P1 has a punctuation error.", "fix": "In P1, add a comma after 'tasks'."}
    out, stats = _finish(changes=[apostrophe, unlisted, REPORT["changes"][0]])
    assert [c["corrected"] for c in out["corrections"]] == ["don't"] and stats["errors_left_to_corrections"] == 2
    assert [w["quote"] for w in out["weaknesses"]] == [r["quote"] for r in out["recommendations"]] == ["It taught me a lot.", unlisted["quote"]]  # nothing else names that error
    spelling = finish(ReviewReport.model_validate(REPORT | {"changes": [apostrophe]}), TEXT, set(), "", MODES["grammar"], analyze(TEXT)["mechanics"])[0]
    assert [w["quote"] for w in spelling["weaknesses"]] == [apostrophe["quote"]]  # there it is what the student asked about
    asked = {mode: build_part("changes", part_schemas(mode, MODES[mode], False)["changes"], mode=mode, essay=ESSAY, text=TEXT, stats=analyze(TEXT), refs=[], principles=[]) for mode in ("comprehensive", "grammar")}
    assert "say nothing about grammar" in asked["comprehensive"][0] and "dont" not in asked["comprehensive"][1].replace(TEXT.split("\n\n")[1], "")
    assert "make mechanics one of the changes" in asked["grammar"][0]


def test_many_errors_are_the_last_step_of_the_plan(monkeypatch):
    errors = [{"quote": q, "corrected": c, "explanation": "Agreement."} for q, c in (("measures rice", "measure rice"), ("cooked forty-two", "cook forty-two"))]
    monkeypatch.setitem(Several.WRITES, "keep", {k: REPORT[k] for k in PARTS["keep"] if k in REPORT} | {"corrections": errors})
    out, seen, _ = _several(monkeypatch, Several())
    steps, verdict = out["result"]["recommendations"], out["result"]["verdict"]
    assert len(out["result"]["corrections"]) == 3 and "the 3 errors listed under Fixes" in steps[-1]["action"] and steps[-1]["quote_ref"] is None
    assert len(steps) == 2 and "errors" not in verdict and "the forty-two pots" in verdict  # the summary ends with the first step, not the last
    monkeypatch.setitem(Several.WRITES, "keep", {k: REPORT[k] for k in PARTS["keep"] if k in REPORT} | {"corrections": errors[:1]})
    out, _, _ = _several(monkeypatch, Several())
    assert len(out["result"]["corrections"]) == 2 and len(out["result"]["recommendations"]) == 1


def test_when_the_reason_for_the_level_fails_its_check_the_main_problem_is_the_reason():
    out, stats = _finish(readiness={"explanation": "Your coach never appears in P2.", "level": "needs_revision"})
    assert out["readiness"] == {"explanation": out["weaknesses"][0]["point"], "level": "needs_revision"} and stats["verdict_sentences_removed"] == 1


def test_a_score_does_not_praise_what_the_advice_wants_changed():
    """Seen on 2026-12-22: "The definition of community in P4 feels earned", 4 of 5, below a main issue that called this definition too general."""
    def scored(**says):
        out, stats = _finish(analyses=REPORT["analyses"] | {d: {"assessment": a, "score": n} for d, (n, a) in says.items()})
        assert all(a["score"] == s["score"] and a["assessment"] == s["rationale"] for a, s in zip(out["analyses"], out["scores"]))
        return {s["dimension"]: s for s in out["scores"]}, out["weaknesses"][0]["point"], stats.get("scores_follow_advice", 0)
    s, issue, n = scored(reflection=(4, "The lesson named in P2 feels earned."), ending=(5, "P2 ends on a lesson with a clear name, well named."))
    assert (s["reflection"]["score"], s["reflection"]["rationale"]) == (3, issue) and s["reflection"]["rubric"].startswith("Functional")
    assert (s["ending"]["score"], s["ending"]["rationale"], n) == (3, "The same problem in P2 holds this back.", 2)
    for fine in ("The forty-two pots in P2 are a clear, funny test.",  # the same paragraph, something else
                 "The lesson named in P1 feels earned.",  # another paragraph
                 "The lesson named in P2 is there, though it comes late."):  # says itself what is missing
        s, _, n = scored(reflection=(4, fine))
        assert (s["reflection"]["score"], s["reflection"]["rationale"], n) == (4, fine, 0), fine


def test_a_shorter_version_keeps_the_words_that_must_survive(monkeypatch):
    monkeypatch.setitem(Several.WRITES, "tighten", {"line_comments": [TIGHTER | {"suggestion": "I cooked rice to test the rule."}]})
    out, _, _ = _several(monkeypatch, Several())
    assert out["result"]["strengths"][0]["quote"] == "forty-two pots of rice" and [c["kind"] for c in out["result"]["line_comments"]] == ["ask"]


def test_the_instructions_name_every_field_in_the_order_of_the_form():
    """Where they differ the model hesitates; a hosted one wrote blanks there instead of going on."""
    from app.analysis.schema import ollama_schema
    form = ollama_schema(MODES["comprehensive"], include_prompt=False)["properties"]
    told = {m.group(1): m.group(2) for m in re.finditer(r"^- (\w+): (.*)$", SYSTEM_CORE, re.M)}
    assert [k for k in told if k in form] == list(form)
    for k in ("changes", "line_comments", "corrections", "strengths"):
        assert re.findall(r"(?:^|[.;] )(\w+) = ", told[k]) == list(form[k]["items"]["properties"]), k


@pytest.mark.parametrize("library", [True, False])
def test_every_part_is_told_the_fields_of_its_form_in_order(library):
    for mode, m in MODES.items():
        for job, shape in part_schemas(mode, m, include_prompt=mode == "prompt_compliance", has_sources=library).items():
            system, _ = build_part(job, shape, mode=mode, essay=ESSAY, text=TEXT, stats=analyze(TEXT), refs=[], principles=[])
            assert ("source_ids" in system) == (library and job == "changes")  # a form without it, and a prompt that asks for it, made the model write it into the advice
            told = {k: v for k, v in re.findall(r"^- (\w+): (.*)$", system, re.M)}
            assert list(told) == list(shape["properties"]), (mode, job)
            for k, form in shape["properties"].items():
                if "properties" in form.get("items", {}) or k == "prompt_analysis":
                    names = list((form["items"] if "items" in form else form)["properties"])
                    assert [w for w in re.findall(r"(?:^|[.;(] ?)(\w+) = ", told[k]) if w in names] == names, (mode, job, k)


def test_when_a_needed_part_fails_for_good_the_others_stop(monkeypatch):
    p = Several({"changes": LLMUnavailable("The AI service is busy."), "judge": "slow"})
    with pytest.raises(LLMUnavailable):
        _several(monkeypatch, p)
    assert "judge" in p.stopped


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


def test_the_page_hears_of_a_new_note_at_once(client, monkeypatch):
    """GET /live answers when there is something the page hasn't seen. It knows whose review it is without asking the database."""
    p = Slow()
    h, rid = _start(client, monkeypatch, p)
    _wait(lambda: (client.get(f"/api/reviews/{rid}/live", headers=h).json().get("result") or {}).get("weaknesses"))
    now = client.get(f"/api/reviews/{rid}/live", headers=h).json()
    assert now["status"] == "running" and now["result"]["partial"] and "reviewed_text" not in now
    t = time.monotonic()
    client.get(f"/api/reviews/{rid}/live?seen={now['n']}", headers=h)
    assert time.monotonic() - t > 1  # nothing new, so it waits a while
    assert client.get(f"/api/reviews/{rid}/live", headers=make_user(client)).json() == {"status": "over"}  # nothing to see for anyone else
    assert client.get(f"/api/reviews/{rid}/live").status_code == 401
    threading.Timer(0.2, p.go.set).start()
    t = time.monotonic()
    while client.get(f"/api/reviews/{rid}/live?seen={now['n']}", headers=h).json() != {"status": "over"}:
        assert time.monotonic() - t < 5
    done = client.get(f"/api/reviews/{rid}", headers=h).json()
    assert done["status"] == "completed" and "partial" not in done["result"]


def test_unfinished_notes_are_never_written_to_the_database(client, monkeypatch):
    from app.db import SessionLocal
    from app.models import Review
    p = Slow()
    h, rid = _start(client, monkeypatch, p)
    _wait(lambda: (client.get(f"/api/reviews/{rid}", headers=h).json()["result"] or {}).get("weaknesses"))
    with SessionLocal() as db:
        assert db.get(Review, rid).result is None
    p.go.set()
    _end(client, rid, h)
    with SessionLocal() as db:
        assert db.get(Review, rid).result["verdict"]
    from app.analysis import grounding
    assert not any(f.cache_info().currsize for f in (grounding._vocab, grounding._numbers, grounding._mentioned, grounding.copied_run))  # nor is the draft kept in memory


def test_a_review_in_line_shows_its_place_and_can_be_cancelled_at_once(client, monkeypatch):
    p = Slow()
    first = _start(client, monkeypatch, p)  # one at a time on a model of one's own, so other students wait

    def another():
        h = make_user(client)
        e = client.post("/api/essays", json={"title": "Pot", "content_html": f"<p>{TEXT}</p>"}, headers=h).json()
        return h, client.post(f"/api/essays/{e['id']}/reviews", json={"mode": "grammar"}, headers=h).json()["id"]

    def live(who, seen=-1):
        return client.get(f"/api/reviews/{who[1]}/live?seen={seen}", headers=who[0]).json()
    try:
        second, third = another(), another()
        assert [(live(w)["status"], live(w)["queue_position"]) for w in (first, second, third)] == [("running", 0), ("queued", 1), ("queued", 2)]
        assert client.get(f"/api/reviews/{third[1]}", headers=third[0]).json()["queue_position"] == 2
        threading.Timer(0.2, lambda: client.post(f"/api/reviews/{second[1]}/cancel", headers=second[0])).start()
        t = time.monotonic()
        assert live(second, live(second)["n"]) == {"status": "over"} and time.monotonic() - t < 1  # the page that waits hears of it
        assert client.get(f"/api/reviews/{second[1]}", headers=second[0]).json()["status"] == "cancelled"
        assert live(third)["queue_position"] == 1
        assert client.post(f"/api/reviews/{third[1]}/cancel", headers=third[0]).json() == {"ok": True}
    finally:
        p.go.set()
    assert _end(client, first[1], first[0])["status"] == "completed"
