"""The Academy: every lesson is whole, what a student writes for it is theirs alone, and the owner's changes survive an update."""
import re
from collections import Counter

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.db import SessionLocal
from app.models import AcademyModule, AcademyProgress, PrincipleCard, UsageEvent
from app.seed.lessons import BY_SLUG, LESSONS, mark, refresh

from .conftest import make_user
from .test_followup import Model

TEXT = "The third dryer sticks, so I lift the door with my hip. My uncle does it while he is on the phone. I counted the noises on the lid of a detergent box."
SEEN = {"words": "The third dryer sticks", "why": "We are in the room at once, because you know which dryer it is.", "at": "I counted the noises", "question": "Which of the noises did you write on the detergent box first?"}


def shown(m) -> str:
    return "\n".join([m["title"], m["summary"], m["body_md"], *(t for e in m["examples"] for t in e.values()), *(t for x in m["mistakes"] for t in x.values()), *m["exercises"], *(r["note"] for r in m["reading"]),
                      *(str(t) for q in m["quiz"] for t in (q["q"], *q["options"], q["explanation"])), *(m["practice"][k] for k in ("title", "ask", "start", "job")), *m["practice"]["steps"], *m["practice"]["look"]])


@pytest.mark.parametrize("m", LESSONS, ids=lambda m: m["slug"])
def test_every_lesson_is_whole(m):
    p, words = m["practice"], len(m["body_md"].split())
    assert 280 <= words <= 520 and m["body_md"].count("## ") >= 2 and m["body_md"].count("**") % 2 == 0
    assert 2 <= len(m["examples"]) <= 3 and all(e["weak"] and e["strong"] and e["note"] for e in m["examples"])
    assert len(m["mistakes"]) == 4 and all(x["what"] and x["instead"] for x in m["mistakes"]) and 1 <= len(m["exercises"]) <= 3
    assert p["title"] and 8 <= p["minutes"] <= 15 and p["ask"] and 3 <= len(p["steps"]) <= 4 and 3 <= len(p["look"]) <= 4 and p["job"] and len(p["words"].split()) >= 4 and p["cards"]
    assert 2 <= len(m["quiz"]) <= 3 and all(len(set(q["options"])) == 3 and q["explanation"] for q in m["quiz"])
    assert m["reading"] and all(r["url"].startswith("https://") and r["note"] for r in m["reading"])
    text = shown(m)
    assert not re.search(r"–|\s—\s|”[.,](?!\w)", text)  # American quotation marks, and no dashes for decoration
    assert not re.search(r"\b\w*(colour|favourite|neighbour|recognis|realis|organis|practis|petrol|behaviour)", text, re.I), "British spelling"


def test_the_right_answer_cant_be_guessed_by_its_place():
    at = Counter(q["answer"] for m in LESSONS for q in m["quiz"])
    assert all(n > 0.25 * at.total() for n in (at[0], at[1], at[2]))
    assert not [q["q"] for m in LESSONS for q in m["quiz"] if re.search(r"\b[Tt]he (first|second|third)\b.*\b(the|a|an) (first|second|third)\b", q["explanation"])]


def test_the_way_through_a_lesson(client, admin_h, user_h):
    row = next(m for m in client.get("/api/academy", headers=user_h).json() if m["slug"] == "openings")
    assert 3 <= row["minutes"] <= 6 and not row["completed"] and not row["written"] and "body_md" not in row
    m = client.get("/api/academy/openings", headers=user_h).json()
    assert set(m["practice"]) == {"title", "minutes", "ask", "steps", "start", "look"} and m["next"]["slug"] == "narrative-development" and m["mine"] == {"text": "", "coached": None}
    right = [q["answer"] for q in m["quiz"]]
    assert client.post("/api/academy/openings/quiz", json={"answers": right}, headers=user_h).json() == {"right": len(right), "of": len(right)}
    assert client.post("/api/academy/openings/quiz", json={"answers": [9]}, headers=user_h).json()["right"] == 0
    assert client.patch("/api/academy/openings/practice", json={"text": TEXT}, headers=user_h).status_code == 200
    client.post("/api/academy/openings/complete", headers=user_h)
    m = client.get("/api/academy/openings", headers=user_h).json()
    assert m["completed"] and m["quiz_score"] == 1 and m["mine"]["text"] == TEXT  # the best result stays
    row = next(m for m in client.get("/api/academy", headers=user_h).json() if m["slug"] == "openings")
    assert row["completed"] and row["written"] and row["touched"] and client.get("/api/me/dashboard", headers=user_h).json()["academy"]["completed"] == 1
    client.post("/api/academy/openings/complete?done=false", headers=user_h)
    assert not client.get("/api/academy/openings", headers=user_h).json()["completed"]


def test_what_was_written_is_nobody_elses(client, user_h):
    text = "The key under the third flower pot was for a house we had already sold."
    client.patch("/api/academy/endings/practice", json={"text": text}, headers=user_h)
    other, admin = make_user(client), make_user(client, admin=True)
    for h in (other, admin):
        assert text[:30] not in client.get("/api/academy/endings", headers=h).text and text[:30] not in client.get("/api/me/export", headers=h).text
    assert text in client.get("/api/me/export", headers=user_h).json()["academy"][0]["practice"]
    assert client.get("/api/academy").status_code == client.patch("/api/academy/endings/practice", json={"text": "x"}).status_code == 401
    assert client.patch("/api/academy/endings/practice", json={"text": "x" * 14_001}, headers=user_h).status_code == 422
    client.post("/api/me/delete-account", json={"password": "password1234"}, headers=user_h)
    with SessionLocal() as db:
        assert not db.scalars(select(AcademyProgress).where(AcademyProgress.practice == text)).all()


def test_what_a_reader_sees_in_it(client, user_h, monkeypatch):
    m = Model(SEEN)
    monkeypatch.setattr("app.analysis.followup.get_provider", lambda: m)
    look = lambda: client.post("/api/academy/openings/look", headers=user_h)  # noqa: E731
    assert look().status_code == 422 and not m.asked  # nothing to read yet
    client.patch("/api/academy/openings/practice", json={"text": TEXT}, headers=user_h)
    assert look().json() == SEEN and client.get("/api/academy/openings", headers=user_h).json()["mine"]["coached"] == SEEN
    assert "The piece: Four doors" in m.asked[0].user and f"<student_piece>\n{TEXT}\n</student_piece>" in m.asked[0].user
    with SessionLocal() as db:
        assert db.scalars(select(UsageEvent).where(UsageEvent.kind == "coach")).all()[-1].meta == {"about": "lesson"}
    monkeypatch.setattr(get_settings(), "coach_per_day", 1)
    assert look().status_code == 429
    monkeypatch.setattr("app.services.asking.why_paused", lambda: "The AI is taking a break.")
    monkeypatch.setattr(get_settings(), "coach_per_day", 9)
    assert look().status_code == 503


def test_principles_that_belong_to_a_lesson(client, user_h):
    with SessionLocal() as db:
        db.add_all([PrincipleCard(name="Let objects carry emotions", category="structure", status="approved", guidance="Choose an object as a symbol.", evidence="a passage of the book"),
                    PrincipleCard(name="Metaphor soup", category="voice", status="draft", guidance="metaphor image symbol"), PrincipleCard(name="Eat breakfast", category="voice", status="approved", guidance="Before an exam.")])
        db.commit()
    got = client.get("/api/academy/metaphors", headers=user_h).json()["library"]
    names = [c["name"] for c in got]
    assert "Let objects carry emotions" in names and not {"Metaphor soup", "Eat breakfast"} & {*names} and "a passage of the book" not in str(got) and len(got) <= 3


def test_the_owners_own_lessons(client, admin_h, user_h):
    new = {"title": "Écrire simply!", "track": "Revision", "body_md": "Text.", "order": 99, "published": False, "mistakes": ["A line from earlier"], "quiz": [{"q": "?", "options": ["a", "b"], "answer": 1}]}
    a, b = (client.post("/api/academy", json=new, headers=admin_h).json() for _ in range(2))
    assert a["slug"] == "crire-simply" and b["slug"] == "crire-simply-2" and a["mistakes"] == [{"what": "A line from earlier", "instead": ""}] and not a["ours"]
    at = f"/api/academy/{a['slug']}"
    assert client.get(at, headers=user_h).status_code == 404 and a["slug"] not in str(client.get("/api/academy", headers=user_h).json())
    assert client.put(at, json=a | {"published": True}, headers=admin_h).json()["published"] and client.get(at, headers=user_h).status_code == 200
    for bad in ({"quiz": [{"q": "?", "options": ["a", "b"], "answer": 2}]}, {"reading": [{"title": "x", "url": "javascript:alert(1)"}]}, {"title": ""}, {"practice": {"minutes": 0}}):
        assert client.put(at, json=a | bad, headers=admin_h).status_code == 422, bad
    assert [client.post("/api/academy", json=new, headers=user_h).status_code, client.put(at, json=a, headers=user_h).status_code, client.delete(at, headers=user_h).status_code, client.post(f"{at}/original", headers=user_h).status_code] == [403] * 4
    assert client.post(f"{at}/original", headers=admin_h).status_code == 404 and client.delete(at, headers=admin_h).status_code == 200 and client.delete(f"/api/academy/{b['slug']}", headers=admin_h).status_code == 200


def test_a_changed_lesson_can_be_undone(client, admin_h):
    m = client.get("/api/academy/pacing", headers=admin_h).json()
    assert m["ours"] and not m["changed"] and m["practice"]["job"]
    m = client.put("/api/academy/pacing", json=m | {"summary": "Mine."}, headers=admin_h).json()
    assert m["changed"] and m["summary"] == "Mine."
    assert client.delete("/api/academy/pacing", headers=admin_h).status_code == 409
    m = client.post("/api/academy/pacing/original", headers=admin_h).json()
    assert not m["changed"] and m["summary"] == BY_SLUG["pacing"]["summary"]


def test_an_update_leaves_the_owners_changes_alone(client):
    slugs = "revising-conclusions", "imagery", "dialogue"
    with SessionLocal() as db:
        short, mine, older = (db.scalar(select(AcademyModule).where(AcademyModule.slug == s)) for s in slugs)
        for k, v in {"title": "Revising conclusions", "summary": "Finding the real ending.", "body_md": "Many drafts end one paragraph too late. Try ending at the strongest image or realisation and see if anything essential is lost.",
                     "examples": [], "mistakes": [], "exercises": [], "quiz": [], "reading": [], "practice": {}, "seeded": ""}.items():
            setattr(short, k, v)  # as it was before there were long lessons
        mine.summary, mine.seeded = "The owner wrote this.", "0" * 64  # MARGIN has a newer text, and the owner has changed theirs
        older.summary = "What MARGIN wrote a month ago."
        older.seeded = mark(older)
        db.commit()
        refresh(db)
        db.commit()
        for m in (short, mine, older):
            db.refresh(m)
        assert short.summary == BY_SLUG[slugs[0]]["summary"] and short.practice["title"] == "Backwards" and older.summary == BY_SLUG[slugs[2]]["summary"]
        assert mine.summary == "The owner wrote this."
        mine.summary = BY_SLUG[slugs[1]]["summary"]
        mine.seeded = mark(mine)
        db.commit()
