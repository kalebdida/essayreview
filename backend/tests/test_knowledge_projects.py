import io
import re
import time
import zlib

import pytest

from .conftest import make_user, ollama_ready

MD = b"""# Writing Openings

## Hooks
An opening should create curiosity and point the essay in a direction. Dramatic hooks are not required; a precise, quiet first line often works better than a loud one.

## Endings
Endings should resolve the essay's movement without summarising. Avoid moralising.
""" + b"Filler sentence about revision practice and drafting. " * 80


def _wait(client, sid, h):
    for _ in range(600):
        s = client.get(f"/api/knowledge/sources/{sid}", headers=h).json()
        if s["status"] in ("ready", "partial", "failed"):
            return s
        time.sleep(0.2)
    raise AssertionError("ingestion timed out")


def test_a_cover_without_text_does_not_make_a_book_incomplete():
    import fitz

    from app.knowledge.extract import extract
    for pages, blank, complete in ((20, 2, True), (20, 9, False)):
        doc = fitz.open()
        for i in range(pages):
            p = doc.new_page()
            if i >= blank:
                p.insert_text((72, 110), f"Page {i + 1}: specific detail earns insight in personal essays.", fontsize=11)
        said = " ".join(extract(doc.tobytes(), ".pdf").warnings)
        assert f"{blank} of {pages} pages" in said and ("no extractable text" not in said) is complete


def _pdf_bytes():
    import pymupdf
    doc = pymupdf.open()
    for i in range(3):
        p = doc.new_page()
        p.insert_text((72, 72), f"Chapter {i + 1}", fontsize=22)
        p.insert_text((72, 110), f"Reflection on page {i + 1}: specific detail earns insight in personal essays.", fontsize=11)
    doc.new_page()  # blank page -> should be reported, not hidden
    doc.set_toc([[1, "Chapter 1", 1], [1, "Chapter 2", 2], [1, "Chapter 3", 3]])
    return doc.tobytes()


def _docx_bytes():
    import docx
    d = docx.Document()
    d.add_heading("Concision", level=1)
    d.add_paragraph("Cut throat-clearing and intensifiers to make room for detail.")
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def _by_words(texts, kind="document"):
    """Stands in for an embedding model: texts with the same words lie close together."""
    out = []
    for t in texts:
        v = [0.01] * 768
        for w in re.findall(r"[a-z]{4,}", t.lower()):
            v[zlib.crc32(w[:5].encode()) % 768] += 1
        out.append(v)
    return out


@pytest.fixture(params=["real", "stand-in"])
def embeddings(request, monkeypatch):
    if request.param == "real" and not ollama_ready("nomic-embed-text:latest"):
        pytest.skip("needs local embedding model")
    if request.param == "stand-in":
        for module in ("ingest", "retrieve"):
            monkeypatch.setattr(f"app.knowledge.{module}.embed_sync", _by_words)


def test_ingest_all_formats_and_search(client, admin_h, embeddings):
    files = [("guide.md", MD), ("book.pdf", _pdf_bytes()), ("tips.docx", _docx_bytes()),
             ("page.html", b"<html><head><title>T</title><script>evil()</script></head><body><nav>menu</nav><article><h1>Voice</h1><p>Write like yourself.</p></article></body></html>"),
             ("note.txt", b"Plain text guidance about transitions between paragraphs.")]
    ids = {}
    for name, data in files:
        r = client.post("/api/knowledge/sources", files={"file": (name, data)}, data={"title": name, "author": "Test Author", "rights": "user_created", "categories": "craft"}, headers=admin_h)
        assert r.status_code == 200, r.text
        ids[name] = r.json()["id"]
    for name, sid in ids.items():
        s = _wait(client, sid, admin_h)
        assert s["status"] in ("ready", "partial"), (name, s["error"])
        assert s["chunk_count"] >= 1
    pdf = client.get(f"/api/knowledge/sources/{ids['book.pdf']}", headers=admin_h).json()
    assert pdf["page_count"] == 4 and pdf["status"] == "ready" and any(w.startswith("1 of 4 pages have no text on them (pages 4)") for w in pdf["warnings"])
    assert [o["title"] for o in pdf["outline"]][:3] == ["Chapter 1", "Chapter 2", "Chapter 3"]
    chunks = client.get(f"/api/knowledge/sources/{ids['book.pdf']}/chunks", headers=admin_h).json()["chunks"]
    assert all(c["page_start"] for c in chunks) and chunks[0]["section"].startswith("Chapter")
    md_chunks = client.get(f"/api/knowledge/sources/{ids['guide.md']}/chunks", headers=admin_h).json()
    assert md_chunks["total"] >= 2 and any("Hooks" in c["section"] for c in md_chunks["chunks"])
    html = client.get(f"/api/knowledge/sources/{ids['page.html']}/chunks", headers=admin_h).json()["chunks"]
    assert "evil" not in html[0]["text"] and "menu" not in html[0]["text"]
    # duplicate detection
    assert client.post("/api/knowledge/sources", files={"file": ("again.md", MD)}, data={"rights": "user_created"}, headers=admin_h).status_code == 409
    # hybrid search with metadata
    res = client.get("/api/knowledge/search", params={"q": "how should an essay opening create curiosity"}, headers=admin_h).json()
    assert res and res[0]["title"] == "guide.md" and res[0]["author"] == "Test Author"
    # private sources are invisible to students
    client.patch(f"/api/knowledge/sources/{ids['guide.md']}", json={"rights": "private_research"}, headers=admin_h)
    student = make_user(client)
    res2 = client.get("/api/knowledge/search", params={"q": "opening curiosity hooks"}, headers=student).json()
    assert all(r["source_id"] != ids["guide.md"] for r in res2)
    # reprocess + delete
    assert client.post(f"/api/knowledge/sources/{ids['note.txt']}/reprocess", headers=admin_h).status_code == 200
    _wait(client, ids["note.txt"], admin_h)
    for sid in ids.values():
        assert client.delete(f"/api/knowledge/sources/{sid}", headers=admin_h).status_code == 200


def test_upload_validation(client, admin_h):
    assert client.post("/api/knowledge/sources", files={"file": ("x.exe", b"MZ")}, headers=admin_h).status_code == 415
    assert client.post("/api/knowledge/sources", files={"file": ("x.pdf", b"not a pdf")}, headers=admin_h).status_code == 422
    assert client.post("/api/knowledge/sources", files={"file": ("x.txt", b"hi")}, data={"rights": "stolen"}, headers=admin_h).status_code == 422


def test_principle_cards_visibility(client, admin_h, user_h):
    c = client.post("/api/principles", json={"name": "Draft idea", "category": "voice", "status": "draft"}, headers=admin_h).json()
    assert all(x["id"] != c["id"] for x in client.get("/api/principles", headers=user_h).json())
    assert client.get(f"/api/principles/{c['id']}", headers=user_h).status_code == 404
    client.put(f"/api/principles/{c['id']}", json={**c, "status": "approved"}, headers=admin_h)
    assert client.get(f"/api/principles/{c['id']}", headers=user_h).status_code == 200
    assert client.post("/api/principles", json={"name": "x"}, headers=user_h).status_code == 403


def test_examples_annotations(client, admin_h, user_h):
    ex = client.post("/api/examples", json={"title": "Sample", "text": "The bus was late. I counted the pigeons."}, headers=admin_h).json()
    assert client.get(f"/api/examples/{ex['id']}", headers=user_h).status_code == 404  # unpublished
    assert client.post(f"/api/examples/{ex['id']}/annotations", json={"quote": "not in text"}, headers=admin_h).status_code == 422
    out = client.post(f"/api/examples/{ex['id']}/annotations", json={"quote": "I counted the pigeons.", "note": "specific"}, headers=admin_h).json()
    assert out["annotations"][0]["start"] == 18


def test_academy_progress_and_quiz(client, user_h):
    mods = client.get("/api/academy", headers=user_h).json()
    assert len(mods) >= 38
    m = client.get("/api/academy/openings", headers=user_h).json()
    assert "answer" not in m["quiz"][0]
    r = client.post("/api/academy/openings/quiz", json={"answers": [1]}, headers=user_h).json()
    assert r["score"] == 1.0
    client.post("/api/academy/openings/complete", headers=user_h)
    assert client.get("/api/me/dashboard", headers=user_h).json()["academy"]["completed"] == 1


def test_application_essay_map(client, user_h):
    p = client.post("/api/projects", json={"name": "2027 apps"}, headers=user_h).json()
    shared = "My grandmother Selam taught me to bake injera in her kitchen in Addis Ababa every Sunday morning."
    for t in [shared + " Baking taught me patience.", shared + " It also shaped my interest in chemistry.", "I built a robot for the regional robotics competition with my team."]:
        client.post("/api/essays", json={"title": t[:20], "content_html": f"<p>{t}</p>", "project_id": p["id"], "essay_type": "supplemental", "category": "community"}, headers=user_h)
    m = client.post(f"/api/projects/{p['id']}/map", headers=user_h).json()
    top = m["pairs"][0]
    assert top["level"] == "high" and "Selam" in top["shared_names_places"]
    assert any(pp["level"] == "low" for pp in m["pairs"])


def test_writing_profile_consent(client):
    h = make_user(client)
    assert client.get("/api/me/writing-profile", headers=h).json()["consent"] is False
    client.patch("/api/me", json={"profile_consent": True, "preferences": {"tone": "direct", "evil": "x"}}, headers=h)
    me = client.get("/api/auth/me", headers=h).json()
    assert me["preferences"] == {"tone": "direct"}
    assert client.get("/api/me/writing-profile", headers=h).json()["consent"] is True
    client.delete("/api/me/writing-profile", headers=h)
    assert client.get("/api/me/writing-profile", headers=h).json()["consent"] is False
