"""Student writing stays private: isolation (including from admins), deletion, no training use, local-only inference."""
import asyncio
import json

from sqlalchemy import func, select

from app.db import SessionLocal
from app.llm.base import LLMResult
from app.models import DatasetItem, Essay, EssayVersion, Review, Suggestion

from .conftest import make_user

ESSAY = ("<p>My grandmother measures rice with the first knuckle of her finger, and for eleven years I believed this was a law of physics.</p>"
         "<p>Then I tested it with forty-two pots of rice in ninth-grade chemistry and learned the rule was local to her pot, not universal.</p>")
GOOD = {"verdict": "A concrete, funny draft whose ending summarises the lesson instead of showing it.",
        "readiness": {"level": "needs_revision", "explanation": "The ending needs one concrete beat."},
        "strengths": [{"point": "P1's knuckle detail makes the grandmother specific.", "quote": "measures rice with the first knuckle of her finger"}],
        "weaknesses": [], "analyses": [], "corrections": [{"quote": "ninth-grade chemistry", "corrected": "ninth-grade Chemistry", "explanation": "course names"}],
        "line_comments": [{"quote": "learned the rule was local to her pot, not universal.", "observation": "P2 states the insight in one clause.",
                           "effect": "The lesson arrives before the reader sees any evidence.", "suggestion": "learned the rule belonged to her pot.", "question": "", "priority": "important"}],
        "recommendations": [{"action": "In P2, show one result from the forty-two pots before stating the rule.", "priority": "important"}]}


def test_an_unforeseen_error_is_noted_for_the_owner_without_a_word_of_the_essay(client, admin_h, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app
    from app.routers import essays
    h = make_user(client, "crash@example.com")
    eid = client.post("/api/essays", json={"content_html": ESSAY}, headers=h).json()["id"]

    def broken(text, limit):
        raise RuntimeError(text)
    monkeypatch.setattr(essays, "analyze", broken)
    r = TestClient(app, raise_server_exceptions=False).get(f"/api/essays/{eid}/stats", headers=h)
    assert r.status_code == 500 and "tell the person who runs it" in r.json()["detail"]
    noted = client.get("/api/admin/errors", headers=admin_h).json()[0]
    assert (noted["where"], noted["message"]) == ("GET /api/essays/{essay_id}/stats", "RuntimeError")
    assert "essay_stats" in noted["detail"] and "grandmother" not in json.dumps(noted)


def test_a_failed_save_does_not_put_the_essay_into_the_server_log(client):
    import pytest
    from sqlalchemy.exc import SQLAlchemyError
    with SessionLocal() as db, pytest.raises(SQLAlchemyError) as failed:
        db.add(EssayVersion(essay_id=987654321, content_text="My grandmother measures rice"))
        db.commit()
    assert "essay_versions" in str(failed.value) and "grandmother" not in str(failed.value)


def test_a_page_that_breaks_is_noted_without_saying_whose_it_was(client, admin_h):
    h = make_user(client, "page@example.com")
    said = {"page": "/essays/N", "kind": "TypeError", "at": "at draw (https://margin.example/_next/static/chunks/a1.js:1:200)"}
    assert client.post("/api/page-error", json=said).status_code == 401
    assert client.post("/api/page-error", json=said, headers=h).json() == {"ok": True}
    noted = client.get("/api/admin/errors", headers=admin_h).json()[0]
    assert (noted["where"], noted["message"], noted["detail"]) == ("page /essays/N", "TypeError", said["at"]) and "example.com" not in json.dumps(noted)
    for wrong in ({"page": "/essays/My grandmother"}, {"kind": "My grandmother measures"}, {"at": "x" * 1501}):
        assert client.post("/api/page-error", json=said | wrong, headers=h).status_code == 422


def fake(monkeypatch):
    from app.llm import registry

    class Fake:
        async def generate(self, system, user, **kw):
            return LLMResult(text=json.dumps(GOOD), model="fake:1", prompt_tokens=1, output_tokens=1, duration_ms=1)

        async def health(self):
            return {"ok": True, "models": ["fake:1"]}
    monkeypatch.setattr(registry, "_provider", Fake())


def reviewed_essay(client, h):
    e = client.post("/api/essays", json={"title": "Rice", "content_html": ESSAY}, headers=h).json()
    rid = client.post(f"/api/essays/{e['id']}/reviews", json={"mode": "line_by_line"}, headers=h).json()["id"]
    for _ in range(200):
        if client.get(f"/api/reviews/{rid}", headers=h).json()["status"] in ("completed", "failed"):
            break
        asyncio.run(asyncio.sleep(0.03))
    return e["id"], rid


def counts(eid):
    db = SessionLocal()
    try:
        return {m.__name__: db.scalar(select(func.count()).select_from(m).where(m.essay_id == eid)) for m in (EssayVersion, Review, Suggestion)} | \
               {"Essay": db.scalar(select(func.count(Essay.id)).where(Essay.id == eid))}
    finally:
        db.close()


def test_admins_cannot_read_student_essays_or_reviews(client, monkeypatch):
    fake(monkeypatch)
    h = make_user(client)
    admin = make_user(client, admin=True)
    eid, rid = reviewed_essay(client, h)
    assert client.get(f"/api/essays/{eid}", headers=admin).status_code == 404
    assert client.get(f"/api/reviews/{rid}", headers=admin).status_code == 404
    assert client.get(f"/api/essays/{eid}/versions", headers=admin).status_code == 404
    # nothing an admin can list contains the essay's text
    for path in ("/api/admin/overview", "/api/admin/users", "/api/admin/quality", "/api/admin/errors", "/api/admin/usage", "/api/admin/dataset"):
        r = client.get(path, headers=admin)
        assert r.status_code == 200, path
        assert "grandmother" not in r.text, path


def test_deleting_an_essay_deletes_its_versions_reviews_and_suggestions(client, monkeypatch):
    fake(monkeypatch)
    h = make_user(client)
    eid, _ = reviewed_essay(client, h)
    before = counts(eid)
    assert before["Review"] == 1 and before["Suggestion"] >= 1 and before["EssayVersion"] >= 1
    assert client.delete(f"/api/essays/{eid}", headers=h).status_code == 200
    assert counts(eid) == {"EssayVersion": 0, "Review": 0, "Suggestion": 0, "Essay": 0}


def test_reviews_never_add_student_writing_to_a_training_set(client, monkeypatch):
    fake(monkeypatch)
    h = make_user(client)
    db = SessionLocal()
    n0 = db.scalar(select(func.count(DatasetItem.id)))
    db.close()
    reviewed_essay(client, h)
    db = SessionLocal()
    try:
        assert db.scalar(select(func.count(DatasetItem.id))) == n0
        assert not db.scalar(select(func.count(DatasetItem.id)).where(DatasetItem.text.contains("grandmother")))
    finally:
        db.close()


def test_dataset_requires_explicit_provenance(client, admin_h):
    r = client.post("/api/admin/dataset", json={"text": "An essay a student pasted somewhere.", "category": "personal_statement", "provenance": "scraped"}, headers=admin_h)
    assert r.status_code == 422


def test_inference_is_local_only():
    import pytest

    from app.llm import registry
    from app.llm.base import LLMUnavailable
    assert registry.inference_is_local("http://127.0.0.1:11434")
    assert registry.inference_is_local("http://localhost:11434")
    assert registry.inference_is_local("http://192.168.1.20:11434")
    assert registry.inference_is_local("http://ollama:11434")
    assert not registry.inference_is_local("http://8.8.8.8:11434")
    assert registry.inference_is_local()  # the configured default
    # there is no cloud provider to switch to, silently or otherwise
    from app.config import get_settings
    s = get_settings()
    old, saved = s.llm_provider, registry._provider
    try:
        s.llm_provider, registry._provider = "openai", None
        with pytest.raises(LLMUnavailable):
            registry.get_provider()
    finally:
        s.llm_provider, registry._provider = old, saved
