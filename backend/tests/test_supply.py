"""The supplier inbox: raw files in, reading and studying automatic, nothing private leaking out."""
import asyncio
import functools
import io
import json
import re
import time
import zipfile
from types import SimpleNamespace

import pytest

from app.config import get_settings
from app.db import SessionLocal
from app.knowledge import ingest
from app.knowledge.extract import extract, ocr_available
from app.knowledge.metadata import guess
from app.knowledge.retrieve import search
from app.llm.base import LLMResult, LLMUnavailable
from app.models import ExampleAnnotation, ExampleEssay, KnowledgeChunk, KnowledgeSource, PrincipleCard, Review, User
from app.services import worker

from .conftest import make_user

CHAPTER = ("When you revise, look for the sentence that explains what the scene has already shown and take it out. Readers enjoy working out a feeling "
           "from what a character does with their hands. ") + "Good revision is patient work and it rewards several short sessions over a single long one. " * 12


@functools.cache  # ZIP files embed the time: building one twice wouldn't give the same bytes
def epub(title="Quiet Revisions", author="Mara Ellery", encrypted=False):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/book.opf"/></rootfiles></container>')
        if encrypted:
            z.writestr("META-INF/encryption.xml", '<encryption><CipherReference URI="OEBPS/b.xhtml"/></encryption>')
        z.writestr("OEBPS/book.opf", f'<package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/"><metadata><dc:title>{title}</dc:title><dc:creator>{author}</dc:creator></metadata>'
                   '<manifest><item id="z" href="b.xhtml"/><item id="a" href="a%20one.xhtml"/></manifest><spine><itemref idref="a"/><itemref idref="z"/></spine></package>')
        z.writestr("OEBPS/a one.xhtml", "<html><body><h1>First chapter</h1><div>Div text only.</div><ul><li><p>Nested once.</p></li></ul></body></html>")
        z.writestr("OEBPS/b.xhtml", f"<html><body><h1>Second chapter</h1><p>{CHAPTER}</p></body></html>")
    return b.getvalue()


def zipped(files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, d in files.items():
            z.writestr(n, d)
    return b.getvalue()


class FakeModel:
    def __init__(self, *answers):
        self.answers, self.seen, self.up = list(answers), [], True

    async def health(self):
        return {"ok": self.up}

    async def generate(self, system, user, **kw):
        self.seen.append(user)
        a = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(a, BaseException):
            raise a
        return LLMResult(text=a if isinstance(a, str) else json.dumps(a), model="fake")


@pytest.fixture
def quiet(monkeypatch):
    """Take the background thread out of the picture and drive the worker by hand, with stand-in embeddings."""
    import hashlib
    worker.stop()

    def fake_embed(texts, kind="document"):  # same first words → same vector; otherwise unrelated
        out = []
        for t in texts:
            h = hashlib.sha256(" ".join(t.lower().split()[:4]).encode()).digest()
            out.append([(b - 127.5) / 127.5 for b in h * 24])
        return out
    monkeypatch.setattr("app.knowledge.ingest.embed_sync", fake_embed)
    monkeypatch.setattr("app.knowledge.read.embed_sync", fake_embed)
    db = SessionLocal()
    db.query(KnowledgeSource).update({"read_status": "off"})
    db.query(ExampleEssay).update({"study_status": "off"})
    db.query(Review).filter(Review.status.in_(["queued", "running"])).update({"status": "failed"})
    db.commit()
    yield db
    db.close()
    worker.start()


def drain(db, n=60):
    for _ in range(n):
        if not worker.step(db):
            return
    raise AssertionError("worker never ran dry")


def use(monkeypatch, model):
    monkeypatch.setattr("app.services.worker.get_provider", lambda *a: model)
    monkeypatch.setattr("app.knowledge.read.get_provider", lambda: model)
    monkeypatch.setattr("app.knowledge.study.get_provider", lambda: model)
    return model


# ---------- files ----------
def test_epub_reads_chapters_in_spine_order_without_duplicates():
    ex = extract(epub(), ".epub")
    assert [b.heading for b in ex.blocks if b.heading] == ["First chapter", "Second chapter"]
    assert [b.text for b in ex.blocks[1:3]] == ["Div text only.", "Nested once."]
    assert guess(ex, "download (3).epub") == ("Quiet Revisions", "Mara Ellery")
    with pytest.raises(ValueError, match="copy-protected"):
        extract(epub(encrypted=True), ".epub")


def test_title_and_author_come_from_the_file_or_stay_blank():
    html = b"<html><head><title>x</title></head><body><h1>How to End an Essay</h1><p>By Dana Whitlock</p><p>Endings matter.</p></body></html>"
    assert guess(extract(html, ".html"), "saved-page.html") == ("How to End an Essay", "Dana Whitlock")
    assert guess(extract(b"Plain words with no byline.", ".txt"), "on_writing-well.txt") == ("on writing well", "")


@pytest.mark.skipif(not ocr_available(), reason="needs tesseract")
def test_photo_of_a_page_is_read_with_ocr():
    import pymupdf
    d = pymupdf.open()
    d.new_page(width=600, height=200).insert_text((30, 80), "Specific detail earns the reader's trust.", fontsize=22)
    ex = extract(d[0].get_pixmap(dpi=200).tobytes("png"), ".png")
    assert "Specific detail earns" in ex.blocks[0].text and ex.ocr_used


# ---------- books and articles ----------
GOOD = {"evidence": "When you revise, look for the sentence that explains what the scene has already shown and take it out.",
        "name": "Remove explanations the scene covers", "category": "concision", "problem": "Sentences repeat what a scene already makes clear.",
        "guidance": "After revising a scene, delete any sentence explaining its feeling: readers enjoy working it out from what was already shown."}


def test_supply_reads_a_zip_and_lessons_go_live(client, admin_h, user_h, quiet, monkeypatch):
    invented = {**GOOD, "evidence": "The best essays always mention a grandmother and her kitchen.", "name": "Mention family"}
    copied = {**GOOD, "name": "Work patiently", "guidance": "Remember that good revision is patient work and it rewards several short sessions over a single long one."}
    named = {**GOOD, "name": "Please readers at colleges", "guidance": "After revising a scene, delete the sentence explaining feeling because readers at Stanford already see it."}
    fake = use(monkeypatch, FakeModel({"cards": [GOOD, invented, copied]}, {"cards": [named, {**GOOD}]}, {"cards": []}))
    z = zipped({"books/quiet.epub": epub(), "__MACOSX/x": b"junk", "notes.xyz": b"?", "old.mobi": b"BOOKMOBI", "broken.pdf": b"nope",
                "article.txt": ("Second source about revising scenes. " + CHAPTER).encode()})
    r = client.post("/api/supply", files={"file": ("pile.zip", z)}, headers=admin_h).json()["results"]
    by = {x["file"]: x for x in r}
    assert by["quiet.epub"]["ok"] and by["article.txt"]["ok"] and len(r) == 5
    assert "EPUB or PDF" in by["old.mobi"]["message"] and not by["broken.pdf"]["ok"] and not by["notes.xyz"]["ok"]
    drain(quiet)
    box = client.get("/api/supply", headers=admin_h).json()
    book = next(s for s in box["sources"] if s["id"] == by["quiet.epub"]["source_id"])
    assert (book["title"], book["author"], book["state"], book["lessons"], book["drafts"]) == ("Quiet Revisions", "Mara Ellery", "done", 1, 0)
    assert "lesson" in book["message"] and "<passage>" in fake.seen[0]
    article = next(s for s in box["sources"] if s["id"] == by["article.txt"]["source_id"])
    assert article["lessons"] == 0 and article["drafts"] == 1  # the repeat was skipped, the one naming a college waits for a person
    # the lesson is live for students, without the copyrighted passage behind it
    mine = [c for c in client.get("/api/principles", headers=user_h).json() if c["source_id"] == book["id"]]
    assert len(mine) == 1 and mine[0]["evidence"] == "" and mine[0]["source_label"] == "Quiet Revisions by Mara Ellery"
    assert GOOD["evidence"] in next(c for c in client.get("/api/principles", headers=admin_h).json() if c["id"] == mine[0]["id"])["evidence"]
    # the same file again is recognised
    again = client.post("/api/supply", files={"file": ("copy.epub", epub())}, headers=admin_h).json()["results"][0]
    assert not again["ok"] and "Already sent" in again["message"]
    # removing the book removes what was learned from it
    client.delete(f"/api/knowledge/sources/{book['id']}", headers=admin_h)
    assert not [c for c in client.get("/api/principles", headers=admin_h).json() if c["name"] == GOOD["name"] and c["status"] == "approved"]


def test_a_book_stays_in_use_while_it_is_indexed_again(client, admin_h, quiet, monkeypatch):
    """When MARGIN learned to read titles better, five books had to be indexed again on a day on which the AI's allowance was used up."""
    from app.knowledge.retrieve import keyword_search, visible_source_ids
    from app.llm.budget import BudgetReached
    use(monkeypatch, FakeModel({"cards": []}))
    text = b"# Begin small\n\n" + b"The marmoset sentence should come first. " * 60
    sid = client.post("/api/supply", files={"file": ("again.md", text)}, headers=admin_h).json()["results"][0]["source_id"]
    assert sid not in visible_source_ids(quiet, True)  # new, and not indexed yet
    drain(quiet)
    found = lambda: [i for i, _ in keyword_search(quiet, "marmoset", 5, visible_source_ids(quiet, True))]  # noqa: E731
    before = found()
    assert before
    client.post(f"/api/knowledge/sources/{sid}/reprocess", headers=admin_h)
    from app.knowledge import ingest
    embed = ingest.embed_sync

    def refuse(*a, **k):
        raise BudgetReached("not now")
    monkeypatch.setattr(ingest, "embed_sync", refuse)
    with pytest.raises(BudgetReached):
        worker.step(quiet)
    quiet.expire_all()
    s = quiet.get(KnowledgeSource, sid)
    assert (s.status, s.stage) == ("pending", "Waiting for the next AI allowance") and found() == before
    monkeypatch.setattr(ingest, "embed_sync", embed)
    drain(quiet)
    quiet.expire_all()
    assert quiet.get(KnowledgeSource, sid).status == "ready" and len(found()) == len(before)
    client.delete(f"/api/knowledge/sources/{sid}", headers=admin_h)


def test_auto_cards_can_be_switched_off_and_private_sources_never_go_live(client, admin_h, quiet, monkeypatch):
    use(monkeypatch, FakeModel({"cards": [GOOD]}))
    sid = client.post("/api/supply", files={"file": ("p.epub", epub(title="Private one"))}, headers=admin_h).json()["results"][0]["source_id"]
    client.patch(f"/api/knowledge/sources/{sid}", json={"rights": "private_research"}, headers=admin_h)
    drain(quiet)
    quiet.expire_all()
    assert [c.status for c in quiet.query(PrincipleCard).filter_by(source_id=sid)] == ["draft"]
    client.delete(f"/api/knowledge/sources/{sid}", headers=admin_h)


def test_reading_waits_for_reviews_and_survives_a_missing_model(client, admin_h, quiet, monkeypatch):
    fake = use(monkeypatch, FakeModel(LLMUnavailable("Ollama is not running"), {"cards": [GOOD]}))
    stub = ingest.embed_sync

    def down(*a, **k):
        raise LLMUnavailable("Ollama is not running")
    monkeypatch.setattr("app.knowledge.ingest.embed_sync", down)
    sid = client.post("/api/supply", files={"file": ("w.epub", epub(title="Waiting"))}, headers=admin_h).json()["results"][0]["source_id"]
    find = lambda: next(s for s in client.get("/api/supply", headers=admin_h).json()["sources"] if s["id"] == sid)  # noqa: E731
    with pytest.raises(LLMUnavailable):
        worker.step(quiet)
    assert find()["state"] == "waiting" and "Waiting for the language model" in find()["message"]  # kept in the queue, not failed
    monkeypatch.setattr("app.knowledge.ingest.embed_sync", stub)
    assert worker.step(quiet)
    h = make_user(client)
    eid = client.post("/api/essays", json={"title": "t", "content_html": "<p>words</p>"}, headers=h).json()["id"]
    uid = quiet.query(User).order_by(User.id.desc()).first().id
    rv = Review(essay_id=eid, user_id=uid, mode="grammar", status="queued")
    quiet.add(rv)
    quiet.commit()
    assert worker.step(quiet) is False and not fake.seen  # a student is waiting: the book can wait
    rv.status = "failed"
    quiet.commit()
    with pytest.raises(LLMUnavailable):
        worker.step(quiet)
    assert find()["state"] == "working" and "Waiting for the language model" in find()["message"]
    # reviews look up a book's advice, but not its spelling lists
    ids = [c.id for c in quiet.query(KnowledgeChunk).filter_by(source_id=sid)]
    quiet.query(KnowledgeChunk).filter_by(id=ids[-1]).update({"section": "Waiting › VI. Spelling"})
    quiet.commit()
    for craft_only in (False, True):
        found = {r["section"] for r in search(quiet, "revision patient work", 6, craft_only=craft_only)}
        assert ("Waiting › VI. Spelling" in found) is not craft_only
    fake.up = False
    with pytest.raises(LLMUnavailable):
        worker.step(quiet)
    assert "Waiting for the language model" in find()["message"]
    fake.up, fake.answers = True, [asyncio.CancelledError(), {"cards": [GOOD]}]  # it is back, but a review interrupts
    assert worker.step(quiet) is False and find()["message"].startswith("Reading")
    drain(quiet)
    quiet.expire_all()
    assert quiet.get(KnowledgeSource, sid).read_status == "done"
    client.delete(f"/api/knowledge/sources/{sid}", headers=admin_h)


def test_spelling_and_usage_rules_never_become_lessons():
    """All of these went live when the real model read a 1918 style guide from start to end."""
    from app.knowledge.read import card_category, check_card, skippable
    passage = ("Write to-day, to-night, to-morrow (but not together) with a hyphen. Write any one, every one, some one as two words. "
               "Respective, respectively. These words may usually be omitted with advantage. Do not break sentences in two. In other words, do not use periods for commas. "
               "Prefer the specific to the general, the definite to the vague, the concrete to the abstract.")

    def verdict(name, problem, guidance, evidence, category="structure"):
        return check_card({"name": name, "problem": problem, "guidance": guidance, "evidence": evidence, "category": category}, passage)[0]
    hyphen = "Write to-day, to-night, to-morrow (but not together) with a hyphen."
    assert verdict("Hyphenate time phrases", "Single words stand in for hyphenated phrases.", "Hyphenate phrases like to-day and to-morrow whenever you write them.", hyphen) == "drop"
    assert verdict("Two-word phrases", "Phrases are joined.", "Write phrases like any one and some one as two separate words.", "Write any one, every one, some one as two words.") == "drop"
    assert verdict("Fix broken sentences", "Sentences are broken in two.", "Replace periods with commas so sentences do not break in two.", "Do not break sentences in two.") == "drop"
    concrete = ("Prefer the concrete", "General and vague words leave nothing definite.", "Choose the specific, concrete word over the general or abstract one.",
                "Prefer the specific to the general, the definite to the vague, the concrete to the abstract.")
    assert verdict(*concrete) == "live"
    # models mislabel craft advice as mechanics, so the words decide, not the label
    assert verdict(*concrete, category="mechanics") == "live"
    assert card_category({"category": "mechanics", "name": "Return to the opening", "problem": "The ending announces a lesson.", "guidance": "Show what is different."}) == "ending"
    assert verdict("Keep things together", "Definite words are broken up.", "Write the general before the definite and the vague.", concrete[3], category="mechanics") == "drop"
    # the category decides which reviews a lesson reaches, so it has to fit the words
    assert card_category({"category": "prompt_fulfillment", "name": concrete[0], "problem": concrete[1], "guidance": concrete[2]}) == "specificity"
    assert card_category({"category": "prompt_fulfillment", "name": "Answer the question", "problem": "The prompt is ignored.", "guidance": "Say it early."}) == "prompt_fulfillment"
    assert skippable("Contents") and skippable("On Writing › VI. Spelling") and skippable("On Writing › The Full Project Gutenberg License")
    assert not skippable("The Glossary of Happiness › Finding a subject") and not skippable("Taking poetic license")


def test_a_lesson_may_name_the_numbers_of_an_exercise_but_not_figures_about_readers(monkeypatch):
    from app.knowledge.read import ABOUT, card_category, check_card
    monkeypatch.setattr("app.knowledge.read.embed_sync", lambda texts, kind="document": [[1.0, 0.0] for _ in texts])  # what it is about isn't the question here
    from app.analysis.modes import DIMENSIONS
    assert set(DIMENSIONS) - {"technical"} == set(ABOUT) - {"subject", "process", "mechanics"}
    passage = ("Walk through your room and list ten things that nobody else owns. Pick the three that need a story to be explained. A reader spends eight minutes on an application, "
               "so begin with the oddest one. Ask a recommender who knows your odd side for the letter of recommendation.")

    def verdict(guidance, evidence=0, **more):
        return check_card({"name": "Start from odd things you own", "problem": "The subject could belong to anybody.", "category": "subject", "guidance": guidance,
                           "evidence": re.split(r"(?<=\.) ", passage)[evidence], **more}, passage)
    assert verdict("Look around your room and note ten things only you own. Keep the three that can't be explained without a story, and begin with one of them.") == ("live", "")
    assert verdict("Look around your room and note twelve things only you own, then begin with the story of the oddest one.")[0] == "draft"  # the book says ten
    assert verdict("A reader has eight minutes for an application, so put the oddest thing you own first.", 2)[0] == "draft"
    assert verdict("Choose a recommender who knows your odd side for your letter of recommendation, and list your things.", 3) == ("drop", "about another part of the application")
    assert card_category({"category": "subject", "name": "Start from odd things you own", "problem": "", "guidance": "Choose the thing that needs a story."}) == "subject"
    assert card_category({"category": "process", "name": "Let it rest", "problem": "", "guidance": "Put the draft away for a day and read it aloud."}) == "process"
    assert card_category({"category": "something new", "name": "Give it a tone", "problem": "", "guidance": "Say it the way you talk."}) == "voice"


def test_a_book_is_read_again_while_its_old_lessons_stay_in_use(client, admin_h, user_h, quiet, monkeypatch):
    use(monkeypatch, FakeModel({"cards": [GOOD]}))
    sid = client.post("/api/supply", files={"file": ("twice.txt", ("A book that is read twice. " + CHAPTER).encode())}, headers=admin_h).json()["results"][0]["source_id"]
    live = lambda: [c["guidance"] for c in client.get("/api/principles", headers=user_h).json() if c["source_id"] == sid]  # noqa: E731
    quiet.query(PrincipleCard).filter(PrincipleCard.name == GOOD["name"]).delete()  # what other tests have learned
    quiet.commit()
    drain(quiet)
    assert live() == [GOOD["guidance"]]
    better = {**GOOD, "guidance": "After revising a scene, cover every sentence that names its feeling with your hand and read on. If the feeling is still there, take the sentence out for good."}
    model = use(monkeypatch, FakeModel({"cards": [better]}))
    client.post(f"/api/supply/sources/{sid}/read", headers=admin_h)
    model.answers = [LLMUnavailable("away")]
    with pytest.raises(LLMUnavailable):
        worker.step(quiet)
    assert live() == [GOOD["guidance"]]  # nothing is lost while it waits
    kept = PrincipleCard(name="Saved by a student", category="voice", guidance="An older lesson somebody wants to keep.", source_id=sid, origin="auto", status="approved")
    kept.created_at = quiet.query(PrincipleCard).filter_by(source_id=sid).first().created_at
    quiet.add(kept)
    quiet.commit()
    client.post("/api/saved", json={"kind": "principle", "ref_id": kept.id}, headers=user_h)
    model.answers = [{"cards": [better]}]
    worker.step(quiet)
    assert sorted(live()) == sorted([GOOD["guidance"], better["guidance"], kept.guidance])  # not taken for a repeat of its own older self
    drain(quiet)
    quiet.expire_all()
    s = quiet.get(KnowledgeSource, sid)
    assert sorted(live()) == sorted([better["guidance"], kept.guidance]) and (s.read_status, s.read_again_at) == ("done", None) and "2 lessons " in s.read_note
    client.delete(f"/api/knowledge/sources/{sid}", headers=admin_h)


def test_a_faithful_rewording_passes_on_meaning_when_few_words_match(monkeypatch):
    from app.knowledge import read
    passage = "Return to an object, a place or a habit from the opening and show what is different now."
    card = {"name": "Bring the start back", "problem": "Endings feel detached.", "category": "ending", "evidence": passage,
            "guidance": "Revisit a key element of your opening and highlight the contrast between then and today."}
    read._vectors.clear()
    monkeypatch.setattr(read, "embed_sync", lambda texts, kind="document": [[1.0, 0.0] for _ in texts])
    assert read.check_card(card, passage)[0] == "live"
    read._vectors.clear()
    monkeypatch.setattr(read, "embed_sync", lambda texts, kind="document": [[1.0, 0.0] if t == passage else [0.0, 1.0] for t in texts])
    assert read.check_card(card, passage) == ("drop", "says something the passage doesn't")
    read._vectors.clear()


def test_a_lesson_is_compared_with_what_stands_around_its_quote(monkeypatch):
    """Good lessons that were thrown away when the new instructions were first tried on real books."""
    from app.knowledge import read
    passage = ("Most drafts hurry past whatever doesn't fit. Mira has two sides that quarrel, the careful one and the reckless one. She follows them both and sees where they go. "
               "That is why we trust her. Another chapter speaks about commas.")
    assert read._around(passage, "She follows them both and sees where they go.") == passage[45:passage.index(" Another")]
    seen = []
    monkeypatch.setattr(read, "embed_sync", lambda texts, kind="document": seen.extend(texts) or [[1.0, 0.0] for _ in texts])
    card = {"name": "Let contradictions stand", "problem": "The writer smooths over whatever seems inconsistent.", "category": "authenticity", "evidence": "She follows them both and sees where they go.",
            "guidance": "Write down where your sides contradict each other and keep exploring instead of explaining it away."}
    read._vectors.clear()
    assert read.check_card(card, passage) == ("live", "") and any("two sides that quarrel" in t for t in seen)
    read._vectors.clear()
    monkeypatch.setattr(read.get_settings(), "embedding_model", "bge-m3")
    assert read._alike() == read.ALIKE["bge-m3"] != read.ALIKE["nomic"]
    # words that only look like spelling rules; and proofreading in rounds is a way of working
    ok = {**card, "category": "opening", "name": "Begin with an open question"}
    assert read.check_card({**ok, "guidance": "Don't spell out where the essay goes. Capitalize on a question that a single word can open."}, passage)[0] == "live"
    assert read.check_card({**ok, "guidance": "Capitalize the first word and check the spelling of the name."}, passage)[0] == "drop"
    rounds = {**ok, "category": "process", "guidance": "Read the draft once only for its order and once only for spelling and commas."}
    assert read.check_card({**rounds, "name": "Read in separate rounds"}, passage)[0] == "live"
    assert read.check_card({**rounds, "name": "Fix the commas last"}, passage)[0] == "drop"
    read._vectors.clear()


# ---------- accepted essays ----------
def essay(n, extra=""):
    return (f"The bus was already late when I dropped jar number {n + 3} on the kitchen floor. I swept glass for an hour and nobody asked me why. "
            f"I had been certain that careful people never break things. {extra}By spring I was teaching my cousin to sweep. "
            "I handed over the broom and went to look for another jar.")


STUDIED = {"found": [{"quote": "The bus was already late when I dropped jar", "technique": "opens_in_a_moment", "why": "The first line puts the reader inside a small accident."},
                     {"quote": "I handed over the broom and went to look for another jar.", "technique": "ending_stays_open", "why": "Her surgeon father in Paris would be proud of this image."},
                     {"quote": "The bus was already late", "technique": "ending_returns", "why": "Misplaced on purpose."},
                     {"quote": "a sentence that is not there", "technique": "honest_doubt", "why": "Invented."}]}


def test_accepted_essays_are_split_studied_and_kept_private(client, admin_h, user_h, quiet, monkeypatch):
    use(monkeypatch, FakeModel(STUDIED))
    pack = (f"Essay 1\nName: Jordan Placeholder\nPrompt: Describe a community you belong to.\n{essay(1, 'Write to me at jordan@example.com or 555-123-4567. ')}\n\n"
            f"Why this essay works:\n\nThe committee loved the jar and everything it says about persistence and family.\n\nEssay 2\n\n{essay(2)}")
    r = client.post("/api/supply", files={"file": ("Jordan Placeholder accepted.txt", pack.encode())}, data={"kind": "essays"}, headers=admin_h).json()["results"][0]
    assert r["essays"] == 2 and "commentary" in r["message"]
    client.post("/api/supply", files={"file": ("third.txt", essay(3).encode())}, data={"kind": "essays"}, headers=admin_h)
    drain(quiet)
    quiet.expire_all()
    rows = quiet.query(ExampleEssay).filter(ExampleEssay.accepted.is_(True)).order_by(ExampleEssay.id.desc()).limit(3).all()
    first = rows[2]
    assert first.category == "community" and first.prompt.startswith("Describe a community")
    assert "jordan@example.com" not in first.text and "555" not in first.text and "Placeholder" not in first.text + first.title
    assert first.techniques == ["opens_in_a_moment", "ending_stays_open"]
    notes = {a.note for a in quiet.query(ExampleAnnotation).filter_by(example_id=first.id)}
    assert "Open inside a moment. The first line puts the reader inside a small accident." in notes
    assert "End without a moral." in notes  # passage kept, invented explanation dropped
    # no permission: students can't list or open them, and they can't be published by accident
    assert not [e for e in client.get("/api/examples", headers=user_h).json() if e["accepted"]]
    assert client.get(f"/api/examples/{first.id}", headers=user_h).status_code == 404
    body = client.get(f"/api/examples/{first.id}", headers=admin_h).json()
    assert client.put(f"/api/examples/{first.id}", json={**body, "published": True}, headers=admin_h).status_code == 422
    # three essays share a technique, so it becomes a lesson whose count is real and which contains nothing from the essays
    card = next(c for c in client.get("/api/principles", headers=user_h).json() if c["name"] == "Open inside a moment")
    assert card["source_label"] == "Seen in 3 of 3 accepted essays supplied to MARGIN" and "jar" not in json.dumps(card)
    # and it disappears when an essay is withdrawn
    client.delete(f"/api/examples/{first.id}", headers=admin_h)
    assert all(c["name"] != "Open inside a moment" for c in client.get("/api/principles", headers=user_h).json())


def test_permission_publishes_and_long_files_are_explained(client, admin_h, user_h, quiet, monkeypatch):
    use(monkeypatch, FakeModel({"found": []}))
    r = client.post("/api/supply", files={"file": ("ok.txt", essay(9).encode())}, data={"kind": "essays", "may_show": "true"}, headers=admin_h).json()["results"][0]
    assert r["ok"]
    shown = [e for e in client.get("/api/examples", headers=user_h).json() if e["accepted"]]
    assert len(shown) == 1 and "filename" not in shown[0]
    long = client.post("/api/supply", files={"file": ("many.txt", (essay(1) + " ") .encode() * 40)}, data={"kind": "essays"}, headers=admin_h).json()["results"][0]
    assert not long["ok"] and "One essay per file" in long["message"].replace("Send one", "One")


def test_everything_learned_moves_to_another_server_without_reading_again(client, admin_h, user_h, quiet, monkeypatch):
    model = use(monkeypatch, FakeModel(STUDIED))
    client.post("/api/supply", files={"file": ("moved.txt", essay(41, "I counted jars. ").encode())}, data={"kind": "essays"}, headers=admin_h)
    drain(quiet)
    text = "# On Moving House\n\n" + "\n\n".join(f"Passage {i}: a paragraph that turns too early leaves its reader behind, so let the image finish its work first." for i in range(4))
    src = client.post("/api/supply", files={"file": ("moving-house.md", text.encode())}, headers=admin_h).json()["results"][0]["source_id"]
    s = quiet.get(KnowledgeSource, src)
    drain(quiet)
    quiet.refresh(s)
    quiet.add(PrincipleCard(name="Let the image finish", category="imagery", problem="The turn comes early.", guidance="Hold the turn until the picture is complete in the reader's mind.",
                            source_id=src, origin="auto", status="approved", evidence="let the image finish its work first"))
    s.read_status, s.read_note = "done", "Read to the end. 1 lesson now used in reviews."
    quiet.commit()

    assert client.get("/api/supply/library", headers=user_h).status_code == 403  # it holds the originals
    r = client.get("/api/supply/library", headers=admin_h)
    assert r.status_code == 200 and "margin-library.margin" in r.headers["content-disposition"]
    n_essays = quiet.query(ExampleEssay).filter(ExampleEssay.accepted.is_(True)).count()
    again = client.post("/api/supply", files={"file": ("margin-library.margin", r.content)}, headers=admin_h).json()["results"][0]
    assert again["ok"] and "Books and articles: 0. Lessons: 0. Accepted essays: 0." in again["message"]  # loading twice adds nothing

    # a server without them
    moved = quiet.query(ExampleEssay).filter(ExampleEssay.text.contains("I counted jars.")).one()
    client.delete(f"/api/examples/{moved.id}", headers=admin_h)
    client.delete(f"/api/knowledge/sources/{src}", headers=admin_h)
    quiet.query(PrincipleCard).filter(PrincipleCard.name == "Let the image finish").delete()
    quiet.commit()
    quiet.expunge_all()  # SQLite hands out the freed id again; the old row must not linger in this session
    asked = len(model.seen)
    got = client.post("/api/supply", files={"file": ("margin-library.margin", r.content)}, headers=admin_h).json()["results"][0]
    assert "Books and articles: 1. Lessons: 1. Accepted essays: 1." in got["message"], got
    drain(quiet)
    quiet.expire_all()
    assert len(model.seen) == asked  # nothing was read by the model again
    new = quiet.query(KnowledgeSource).filter_by(filename="moving-house.md").one()
    assert (new.status, new.read_status, new.title, new.rights) == ("ready", "done", "On Moving House", "reference_only") and new.chunk_count
    card = quiet.query(PrincipleCard).filter_by(name="Let the image finish").one()
    assert card.source_id == new.id and card.status == "approved" and card.evidence
    e = quiet.query(ExampleEssay).filter(ExampleEssay.text.contains("I counted jars.")).one()
    assert e.study_status == "done" and e.techniques and not e.published and e.permission == "private_study"
    marks = quiet.query(ExampleAnnotation).filter_by(example_id=e.id).all()
    assert marks and all(e.text[m.start:m.end] == m.quote for m in marks)
    assert quiet.query(ExampleEssay).filter(ExampleEssay.accepted.is_(True)).count() == n_essays


def test_a_new_server_can_be_filled_with_a_one_time_token(client, admin_h, quiet, monkeypatch):
    import hashlib
    from app.config import get_settings
    lib = client.get("/api/supply/library", headers=admin_h).content
    send = lambda token: client.post("/api/supply/library", files={"file": ("margin-library.margin", lib)}, headers={"X-Library-Token": token})  # noqa: E731
    assert send("").status_code == send("right").status_code == 404  # off unless switched on
    monkeypatch.setattr(get_settings(), "library_token_sha256", hashlib.sha256(b"right").hexdigest())
    assert send("").status_code == send("wrong").status_code == 404
    r = send("right")
    assert r.status_code == 200 and r.json()["skipped"] > 0 and r.json()["sources"] == 0


def test_a_library_file_is_checked_before_anything_is_added(client, admin_h, quiet):
    def lib(book, files=()):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            z.writestr("library.json", json.dumps(book))
            for n, d in files:
                z.writestr(n, d)
        return client.post("/api/supply", files={"file": ("x.margin", b.getvalue())}, headers=admin_h)
    assert client.post("/api/supply", files={"file": ("x.margin", b"hello")}, headers=admin_h).status_code == 422
    assert lib({"margin_library": 99, "sources": [], "essays": []}).status_code == 422
    assert lib({"margin_library": 1, "sources": ["x"], "essays": []}).status_code == 422
    r = lib({"margin_library": 1, "essays": [{"text": essay(77), "published": True, "permission": "private_study", "accepted": False, "id": 1, "marks": [{"start": 0, "end": 5, "quote": "nope"}]}],
             "sources": [{"filename": "prog.exe", "file": "files/1.exe"}, {"filename": "gone.txt", "file": "files/2.txt"},
                         {"filename": "ok.txt", "file": "files/3.txt", "rights": "anything", "visibility": "everyone", "title": "T" * 900, "id": 1, "read": True,
                          "cards": [{"name": "No guidance"}, "junk", {"name": "Odd status", "guidance": "Do this carefully.", "status": "live"}]}]},
            [("files/1.exe", b"MZ"), ("files/3.txt", b"A plain page about endings that stop on an action, and why they hold.")]).json()["results"][0]
    assert "prog.exe: Unsupported" in r["message"] and "gone.txt: missing" in r["message"] and "Books and articles: 1. Lessons: 0. Accepted essays: 1." in r["message"]
    s = quiet.query(KnowledgeSource).filter_by(filename="ok.txt").one()
    assert s.rights == "private_research" and s.visibility == "admin_only" and len(s.title) == 300  # unknown settings fall back to the strictest
    assert quiet.query(PrincipleCard).filter_by(name="Odd status").one().status == "draft"
    e = quiet.query(ExampleEssay).filter(ExampleEssay.text.contains("jar number 80")).one()
    assert not e.published and e.study_status == "pending" and not quiet.query(ExampleAnnotation).filter_by(example_id=e.id).count()


def test_only_admins_can_supply(client, user_h):
    assert client.post("/api/supply", files={"file": ("a.txt", b"hello")}, headers=user_h).status_code == 403
    assert client.get("/api/supply", headers=user_h).status_code == 403


def test_looking_up_advice_takes_few_questions_to_the_database(client, admin_h, quiet, monkeypatch):
    """The database may be in another building, so their number must not grow with the number of passages. The search
    phrases are MARGIN's own and few, so their meaning is asked for once and remembered."""
    from sqlalchemy import event

    from app.db import engine
    from app.knowledge import ingest, retrieve
    use(monkeypatch, FakeModel({"cards": []}))
    text = "\n\n".join(f"# Part {i}\n\n" + f"Advice number {i} about openings and endings and concrete scenes. " * 25 for i in range(6))
    sid = client.post("/api/supply", files={"file": ("advice.md", text.encode())}, headers=admin_h).json()["results"][0]["source_id"]
    drain(quiet)
    asked, meant, embed = [], [], ingest.embed_sync
    monkeypatch.setattr(retrieve, "_topic_vectors", {})
    monkeypatch.setattr(retrieve, "embed_sync", lambda texts, kind="document": meant.append(texts) or embed(texts, kind))

    def note(conn, cur, statement, *a):
        asked.append(statement)
    event.listen(engine, "before_cursor_execute", note)
    try:
        numbers = []
        for k in (2, 5):
            asked.clear()
            found = retrieve.passages_for(quiet, ["openings that work", "endings that work"], k, per_source=9)
            numbers.append(len(asked))
            assert len(found) == k and [f["id"] for f in found] == [f"S{n + 1}" for n in range(k)] and all(f["text"] and f["title"] for f in found)
    finally:
        event.remove(engine, "before_cursor_execute", note)
    assert numbers[0] == numbers[1] and meant == [["openings that work", "endings that work"]]
    monkeypatch.setattr(retrieve, "embed_sync", lambda *a, **k: 1 / 0)  # the model is away: the remembered phrases still work, new ones are found by their words
    assert retrieve.passages_for(quiet, ["openings that work"], 2)[0]["match"].startswith("semantic")
    assert {f["match"] for f in retrieve.passages_for(quiet, ["concrete scenes"], 2)} == {"keyword"}
    assert "concrete scenes" not in {t for _, t in retrieve._topic_vectors}
    monkeypatch.setattr(retrieve, "_rank", lambda *a, **k: 1 / 0)
    assert len(retrieve.passages_for(quiet, ["openings that work", "endings that work"], 5, per_source=9)) == 5  # found once, remembered until the library changes
    quiet.query(KnowledgeChunk).filter_by(id=found[0]["chunk_id"]).delete()
    quiet.commit()
    with pytest.raises(ZeroDivisionError):
        retrieve.passages_for(quiet, ["openings that work"], 5, per_source=9)
    client.delete(f"/api/knowledge/sources/{sid}", headers=admin_h)


@pytest.mark.skipif(not get_settings().is_postgres, reason="PostgreSQL only: run with MARGIN_TEST_DATABASE_URL")
def test_postgres_holds_vectors_files_and_search_together(client, admin_h, quiet, monkeypatch):
    from sqlalchemy import text

    from app.knowledge.retrieve import keyword_search
    from app.knowledge.store import PgVectorStore, get_store
    use(monkeypatch, FakeModel({"cards": []}))
    assert isinstance(get_store(), PgVectorStore)
    sid = client.post("/api/supply", files={"file": ("pg.txt", b"Marmalade metaphors distract readers. " * 30)}, headers=admin_h).json()["results"][0]["source_id"]
    drain(quiet)
    n = lambda t: quiet.execute(text(f"SELECT count(*) FROM {t} WHERE source_id = :s"), {"s": sid}).scalar()  # noqa: E731
    assert n("knowledge_vectors") == n("knowledge_chunks") > 0 and n("source_files") == 1
    hits = keyword_search(quiet, "a metaphor about marmalade's & | ! :* taste", 5, [sid])  # stemmed match; operators are harmless
    assert hits and hits[0][1] > 0 and keyword_search(quiet, "the of '", 5, [sid]) == []
    vec = quiet.execute(text("SELECT embedding::text FROM knowledge_vectors WHERE source_id = :s LIMIT 1"), {"s": sid}).scalar()
    assert round(get_store().query(json.loads(vec), 1, [sid])[0][1], 3) == 1.0 and get_store().query(json.loads(vec), 1, []) == []
    client.delete(f"/api/knowledge/sources/{sid}", headers=admin_h)
    assert n("knowledge_vectors") == n("source_files") == 0


def test_the_library_search_is_ready_before_a_review_is_asked_for(client, quiet, monkeypatch):
    """Opening a draft gets the meaning of every phrase a review may look up. They are MARGIN's own, so nothing of the draft leaves the site."""
    from app.analysis.modes import ESSAY_TOPICS, MODES
    from app.knowledge import retrieve
    meant = []
    monkeypatch.setattr(retrieve, "_topic_vectors", {})
    monkeypatch.setattr(retrieve, "embed_sync", lambda texts, kind="document": meant.append(texts) or [[1.0, 0.0]] * len(texts))
    monkeypatch.setattr(retrieve, "visible_source_ids", lambda db, private: [])
    monkeypatch.setattr(get_settings(), "llm_provider", "hosted")
    h = make_user(client)
    draft = "Ever since I was young I have been passionate about zebras. My zebra is called Quentin. In conclusion, Quentin taught me patience every single day of that long summer."
    e = client.post("/api/essays", json={"title": "Zebra", "content_html": f"<p>{draft}</p>"}, headers=h).json()["id"]
    assert client.post("/api/reviews/warm-up", json={"essay_id": e, "mode": "comprehensive"}, headers=h).status_code == 202
    for _ in range(100):
        if meant:
            break
        time.sleep(0.02)
    assert len(meant) == 1 and not {"zebra", "zebras", "quentin"} & set(" ".join(meant[0]).lower().split())
    monkeypatch.setattr(retrieve, "visible_source_ids", lambda db, private: [1])
    monkeypatch.setattr(retrieve, "_rank", lambda *a, **k: [])
    look_up = retrieve.make_review_retriever()
    for mode in MODES:
        for category in (*ESSAY_TOPICS, "other"):
            asyncio.run(look_up(mode, SimpleNamespace(category=category), draft + " He was president, captain and founder. She and her award, his medal, him and himself."))
    assert len(meant) == 1  # nothing left to ask
