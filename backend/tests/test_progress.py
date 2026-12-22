"""What became of the passages an earlier review marked (analysis/progress.py): no model, so every answer can be checked exactly."""
import pytest

from app.analysis.progress import LONGEST, Versions, since

from .conftest import make_user

OLD = """My grandmother measures rice with her hands. She thinks recipes are for people who were not paying attention. I learned a lot from her about patience.

When she got sick, I tried to cook for her. The first pot burned. The second was soup. I think that what I really learned is that failure is a teacher. I was very sad and also very determined.

Now i cook every Sunday. The kitchen smells like it did when I was five. In conclusion, my grandmother made me who I am today."""
NEW = """My grandmother measures rice with her hands. She thinks recipes are for people who were not paying attention. For three winters I stood beside her and was not allowed to touch the pot.

When she got sick, I tried to cook for her. The first pot burned. The second was soup. Failure is a teacher. I was very sad and also very determined.

Now I cook every Sunday. The kitchen smells like it did when I was five."""


def fate(quote, old=OLD, new=NEW, exact=False):
    start = old.index(quote)
    state, at = Versions(old, new).fate(start, start + len(quote), exact)
    return state, new[at[0]:at[1]] if at else None


@pytest.mark.parametrize("quote, state, now", [
    ("The first pot burned.", "same", "The first pot burned."),
    ("I was very sad and also very determined.", "same", "I was very sad and also very determined."),
    ("I learned a lot from her about patience.", "changed", "For three winters I stood beside her and was not allowed to touch the pot."),
    ("I think that what I really learned is that failure is a teacher.", "changed", "Failure is a teacher."),
    ("what I really learned is", "changed", "Failure is a teacher."),  # part of a sentence: what the sentence became
    ("In conclusion, my grandmother made me who I am today.", "cut", None),
    ("my grandmother", "cut", None),  # two words that also stand elsewhere: it is about the sentence that is gone
])
def test_each_passage_is_followed_into_the_new_text(quote, state, now):
    assert fate(quote) == (state, now)


def test_one_wrong_letter():
    at = OLD.index(" i ") + 1  # a capital is a change, and the i in "with" isn't this passage
    state, now = Versions(OLD, NEW).fate(at, at + 1)
    assert state == "changed" and NEW[slice(*now)] == "Now I cook every Sunday."
    assert Versions(OLD, NEW.replace("Now I", "Now i")).fate(at, at + 1)[0] == "same"


def test_typographic_quotes_and_line_breaks_are_not_changes_but_a_comma_is():
    old = "She said \"don't stop\" and I didn't stop, not once. Then we ate."
    assert fate("don't stop\" and I didn't stop", old, "She said “don’t stop” and\nI didn’t stop, not once. Then we ate.")[0] == "same"
    assert fate("I didn't stop, not once", old, old.replace("stop, not", "stop not"))[0] == "changed"
    # a doubled blank is a small error of its own, so for those it has to be gone
    assert Versions("I went  home early that day.", "I went home early that day.").fate(2, 12, exact=True)[0] == "changed"
    assert Versions("I went  home early that day.", "I went home early that day.").fate(2, 12)[0] == "same"


def test_a_passage_that_was_moved_is_still_there():
    a, b, c = OLD.split("\n\n")
    assert fate("The second was soup.", OLD, "\n\n".join([b, a, c])) == ("same", "The second was soup.")
    assert fate("The kitchen smells like it did when I was five.", OLD, "\n\n".join([c, a, b]))[0] == "same"


def test_a_paragraph_written_anew():
    a, b, c = OLD.split("\n\n")
    fresh = "The hospital gave us a hot plate and forty minutes. Nobody had told me that lentils need an hour."
    assert fate("The second was soup.", OLD, "\n\n".join([a, fresh, c])) == ("changed", fresh)
    # Where some of its words are found again, that is the place: here "the second", in the second of two new sentences.
    fresh = "The hospital gave us a hot plate and forty minutes. I spilled one bowl, drank the second and carried a third down the corridor."
    assert fate("The second was soup.", OLD, "\n\n".join([a, fresh, c])) == ("changed", fresh[fresh.index("I spilled"):])
    # a whole new part instead of one passage is not shown as its new wording
    long = " ".join(f"Sentence number {n} tells something new about the corridor." for n in range(LONGEST // 8 + 2))
    notes = since({"weaknesses": [note(OLD, "The second was soup.")]}, OLD, "\n\n".join([a, long, c]))
    assert notes[0]["state"] == "changed" and notes[0]["now"]["text"] == "" and notes[0]["now"]["end"] > notes[0]["now"]["start"]


def test_everything_gone_or_nothing_there():
    assert fate("The first pot burned.", OLD, "") == ("cut", None)
    assert fate("The first pot burned.", OLD, "Completely different words, all of them.")[0] == "changed"
    assert since({}, OLD, NEW) == [] and since({"weaknesses": [{"point": "The whole draft drifts.", "quote_ref": None}]}, OLD, NEW) == []


def note(text, quote, **more):
    s = text.index(quote)
    return {"quote": quote, "quote_ref": {"start": s, "end": s + len(quote), "text": quote, "paragraph": text[:s].count("\n\n") + 1}, **more}


RESULT = {"verdict": "Your essay is about rice.", "readiness": {"level": "needs_revision", "explanation": "x"}, "remembered": ["Hardworking"],
          "scores": [{"dimension": "voice", "score": 3, "rationale": "x"}],
          "weaknesses": [note(OLD, "I learned a lot from her about patience.", point="It names patience but shows none.", priority="critical"), {"point": "Whole essay.", "quote_ref": None}],
          "recommendations": [note(OLD, "I learned a lot from her about patience.", action="Put one evening at the stove here.", priority="critical")],
          "line_comments": [note(OLD, "I think that what I really learned is that failure is a teacher.", observation="A run-up.", suggestion="Failure is a teacher.", priority="optional"),
                            note(OLD, "I was very sad and also very determined.", observation="Two feelings, no moment.", question="What did you do that night?")],
          "corrections": [note(OLD, "i cook", corrected="I cook", explanation="I is always a capital.")]}


def test_the_notes_come_back_with_what_became_of_them():
    n = since(RESULT, OLD, NEW)
    assert [(x["kind"], x["state"], x["used"]) for x in n] == [("issue", "changed", False), ("line", "changed", True), ("line", "same", False), ("fix", "changed", True)]
    assert n[0]["step"] == "Put one evening at the stove here." and n[0]["now"]["text"].startswith("For three winters") and n[0]["paragraph"] == 1
    assert n[2]["question"] == "What did you do that night?" and n[1]["before"].startswith("I think that")
    assert all(NEW[x["now"]["start"]:x["now"]["end"]] == x["now"]["text"] and OLD[x["start"]:x["end"]] == x["quote"] for x in n)


def finished(essay_id, headers_user, text, result, mode="comprehensive", status="completed"):
    from app.db import SessionLocal
    from app.models import EssayVersion, Review, Suggestion
    with SessionLocal() as db:
        v = EssayVersion(essay_id=essay_id, content_text=text, content_html=text, word_count=len(text.split()), source="pre_review")
        db.add(v)
        db.flush()
        r = Review(essay_id=essay_id, user_id=headers_user, version_id=v.id, mode=mode, status=status, result=result)
        db.add(r)
        db.flush()
        for c in result.get("line_comments", []):
            db.add(Suggestion(review_id=r.id, essay_id=essay_id, original=c["quote"], start=c["quote_ref"]["start"], end=c["quote_ref"]["end"], status="rejected" if c.get("question") else "pending"))
        db.commit()
        return r.id


def test_a_report_says_what_was_done_since_the_one_before(client):
    h = make_user(client)
    uid = client.get("/api/auth/me", headers=h).json()["id"]
    html = "".join(f"<p>{p}</p>" for p in NEW.split("\n\n"))
    e = client.post("/api/essays", json={"title": "Rice", "content_html": html}, headers=h).json()["id"]
    assert client.get(f"/api/essays/{e}/since", headers=h).json() == {"review": None, "notes": []}
    first = finished(e, uid, OLD, RESULT)
    assert client.get(f"/api/reviews/{first}/since", headers=h).json() == {"earlier": [], "review": None, "notes": []}
    finished(e, uid, OLD, {}, status="failed")
    grammar = finished(e, uid, NEW, {"readiness": {"level": "nearly_ready", "explanation": "x"}}, mode="grammar")
    last = finished(e, uid, NEW, RESULT | {"weaknesses": [], "recommendations": [], "line_comments": [], "corrections": []})

    d = client.get(f"/api/reviews/{last}/since?other={first}", headers=h).json()
    assert [x["id"] for x in d["earlier"]] == [grammar, first]  # newest first, and a review that failed has nothing to compare
    assert d["review"]["id"] == first and d["review"]["readiness"] == "needs_revision" and d["review"]["scores"] == {"voice": 3} and d["review"]["remembered"] == ["Hardworking"]
    assert [n["state"] for n in d["notes"]] == ["changed", "changed", "same", "changed"] and d["notes"][2]["dismissed"] and not d["same_text"]
    assert d["words"] == [len(OLD.split()), len(NEW.split())]
    d = client.get(f"/api/reviews/{last}/since", headers=h).json()
    assert d["review"]["id"] == grammar and d["same_text"] and d["notes"] == []

    # The draft as it is now against the last finished review.
    d = client.get(f"/api/essays/{e}/since", headers=h).json()
    assert d["review"]["id"] == last and d["same_text"]
    # Another essay's review, a later one and somebody else's are all "not found".
    other = client.post("/api/essays", json={"title": "Other", "content_html": html}, headers=h).json()["id"]
    foreign = finished(other, uid, OLD, RESULT)
    for bad in (foreign, last, 10**6):
        assert client.get(f"/api/reviews/{last}/since?other={bad}", headers=h).status_code == 404
    stranger = make_user(client)
    assert client.get(f"/api/reviews/{last}/since", headers=stranger).status_code == 404
    assert client.get(f"/api/essays/{e}/since", headers=stranger).status_code == 404
