"""The right lessons reach the reviewer: picked from the draft and the kind of essay, not the same few for everyone."""
import re

import pytest

from app.analysis.modes import CATEGORY_GUIDANCE, ESSAY_TOPICS, MODES
from app.analysis.engine import grounded_memory
from app.analysis.schema import ollama_schema
from app.analysis.signals import glance, other_colleges, signals
from app.db import SessionLocal
from app.knowledge.retrieve import principles_for
from app.models import PrincipleCard
from app.seed.principles import CARDS

from .conftest import make_user

BORROWED = ("Ever since I was young, I have been fascinated by cooking. I am a dedicated person who works hard.\n\n"
            "My mother showed me the recipes. We cooked on Sundays. The kitchen was small.\n\nIn conclusion, this experience taught me the value of hard work.")
QUIET = "The pot is dented. My grandmother will not replace it.\n\nI used to think she was stubborn. I think now that she was keeping count of something."


@pytest.fixture
def lessons(client):
    """Only MARGIN's own lessons, whatever other tests have added."""
    with SessionLocal() as db:
        names = [c["name"] for c in CARDS]
        db.query(PrincipleCard).filter(PrincipleCard.name.not_in(names), PrincipleCard.status == "approved").update({"status": "archived"})
        db.commit()
        yield lambda text, category, mode="comprehensive": [c["name"] for c in principles_for(
            db, signals(text, category) + [ESSAY_TOPICS[category], MODES[mode]["query"]], MODES[mode]["dims"], 5, () if category == "why_college" else ("institutional_fit",))]


def test_a_draft_gets_lessons_about_its_own_problems(lessons):
    got = lessons(BORROWED, "personal_statement")
    assert {"Start where something is already happening", "Return to something instead of announcing the lesson", "A claim about yourself needs proof beside it"} <= set(got[:3])
    assert signals(QUIET) == [] and got != lessons(QUIET, "personal_statement")


@pytest.mark.parametrize("category, lesson", [("why_college", "Would this fit another college?"), ("why_major", "Follow the question, not the childhood origin"),
                                              ("community", "In a community essay, say what you did there"), ("activity", "Your part, not the club's history"),
                                              ("diversity", "Disagreement is about how you listened"), ("short_answer", "Short answers begin with the answer")])
def test_each_kind_of_essay_gets_its_own_lesson(lessons, category, lesson):
    got = lessons(QUIET, category)
    assert lesson in got and len(got) == len(set(got)) == 5
    if category != "why_college":
        assert "Would this fit another college?" not in got


@pytest.mark.parametrize("text, category, word", [
    ("My coach woke before dawn. He drove his van to the pool. He set out his cones. He never raised his voice. He knew his swimmers. I swam. He timed them.", "personal_statement", "main character"),
    ("I was elected president of the club. I won an award. We took first place. I became captain of the varsity team.", "activity", "achievements"),
    ("I chose the board. While other students were at parties, I soldered. It worked by Monday.", "personal_statement", "comparison"),
    ("The school is prestigious. The campus has labs. I want to go there.", "why_college", "brochure")])
def test_signs_of_common_problems(text, category, word):
    assert any(word in s for s in signals(text, category))


def test_every_kind_of_essay_has_topics_and_guidance():
    assert set(ESSAY_TOPICS) == set(CATEGORY_GUIDANCE)


def test_lessons_are_short_original_and_make_no_claims_about_odds_or_numbers():
    assert len({c["name"] for c in CARDS}) == len(CARDS)
    for c in CARDS:
        assert len(c["guidance"]) <= 400, c["name"]  # what fits in the prompt
        said = " ".join([c["name"], c["problem"], c["guidance"]])
        assert not re.search(r"\d+ ?%|\bchances?\b|\bguarantee|\breddit\b|\bquora\b", said, re.I), c["name"]


def test_another_colleges_name_is_noticed():
    assert other_colleges("I would join the lab at Brenner University. Hollis College has a river.", "Hollis College") == ["Brenner University"]
    assert other_colleges("Hollis has labs. In College I will row.", "Hollis College") == []
    assert other_colleges("I visited Brenner University.", "") == []


def test_the_first_look_needs_no_model():
    g = glance("The pot is dented. She will not replace it. She scrubs it.\n\nI used to think she was stubborn. The handle is loose.")
    assert [p["first"] for p in g["paragraphs"]] == ["The pot is dented.", "I used to think she was stubborn."]
    assert (g["sentences"], g["thinking"], g["you"], g["others"]) == (5, 1, 1, 2)
    assert glance("") == {"paragraphs": [], "sentences": 0, "thinking": 0, "you": 0, "others": 0}


def test_what_a_reader_remembers_comes_from_the_essay():
    text = "I take the clock apart every Sunday. My brother keeps the screws in a jar."
    assert grounded_memory("Takes a clock apart every Sunday", text, "") and grounded_memory("Hardworking", text, "")
    assert not grounded_memory("Dreams of becoming a famous surgeon someday", text, "")
    assert not grounded_memory("Fixes clocks with Marisol", text, "")
    assert "remembered" in ollama_schema(MODES["comprehensive"], False)["properties"]
    assert "remembered" not in ollama_schema(MODES["grammar"], False)["properties"]


def test_the_review_page_gets_the_first_look_at_once(client, monkeypatch):
    monkeypatch.setattr("app.services.queue.enqueue", lambda *a: None)  # the first look needs no model, so none is started
    h = make_user(client)
    e = client.post("/api/essays", json={"title": "Pot", "content_html": "<p>The pot is dented and old. I kept it on the stove when she left for work.</p><p>I used to think nobody noticed it but me, until my brother asked where it was.</p>"}, headers=h).json()
    r = client.post(f"/api/essays/{e['id']}/reviews", json={"mode": "comprehensive"}, headers=h).json()
    assert len(client.get(f"/api/reviews/{r['id']}", headers=h).json()["glance"]["paragraphs"]) == 2
    client.post(f"/api/reviews/{r['id']}/cancel", headers=h)


def test_ways_of_working_are_for_the_library_not_for_a_review(client):
    from app.knowledge.retrieve import make_review_retriever
    with SessionLocal() as db:
        ids = [c.id for c in (PrincipleCard(name="Sleep on the opening and the ending", category="process", description="opening ending reflection voice", guidance="Wait a day.", status="approved"),
                              PrincipleCard(name="Weigh the opening and the ending", category="structure", description="opening ending reflection voice", guidance="Compare them.", status="approved"))
               if db.add(c) or db.commit() or True]
        look_up = make_review_retriever().__closure__[0].cell_contents
        names = [c["name"] for c in look_up("comprehensive", "personal_statement", BORROWED)[1]]
        assert "Weigh the opening and the ending" in names and "Sleep on the opening and the ending" not in names
        db.query(PrincipleCard).filter(PrincipleCard.id.in_(ids)).delete()
        db.commit()


def test_a_long_lesson_ends_with_a_whole_sentence():
    from app.analysis.prompts import _whole
    assert _whole("One two. Three four? Five six seven", 22) == "One two. Three four?"
    assert _whole("One two. Three four?", 400) == "One two. Three four?"
    assert _whole("no end anywhere here", 6) == "no end"
