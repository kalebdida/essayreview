import difflib
import hashlib
from collections import Counter
from datetime import timedelta, timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..analysis.text_stats import analyze, html_to_text, sentences, word_count
from ..config import get_settings
from ..db import get_db
from ..deps import get_current_user
from ..inputs import Input
from ..models import Essay, EssayVersion, Review, Suggestion, User, now

router = APIRouter(prefix="/api/essays", tags=["essays"])
CATEGORIES = ["personal_statement", "why_college", "why_major", "community", "diversity", "intellectual", "activity", "short_answer", "scholarship", "other"]
SNAPSHOT_MINUTES, SNAPSHOTS_KEPT = 10, 20  # how long autosaves go into the same line of the history, and how many such lines an essay keeps


class EssayIn(Input):
    title: str = Field(default="Untitled essay", max_length=255)
    essay_type: str = Field(default="personal_statement", pattern="^(personal_statement|supplemental)$")
    category: str = "personal_statement"
    institution: str = Field(default="", max_length=200)
    prompt: str = Field(default="", max_length=4000)
    word_limit: int | None = Field(default=None, ge=1, le=10000)
    intended_major: str = Field(default="", max_length=200)
    context: str = Field(default="", max_length=4000)
    research_notes: str = Field(default="", max_length=12000)
    content_html: str = ""
    project_id: int | None = None
    deadline: str | None = None
    status: str = "drafting"


class EssayPatch(Input):
    title: str | None = None
    category: str | None = None
    essay_type: str | None = None
    institution: str | None = None
    prompt: str | None = None
    word_limit: int | None = None
    intended_major: str | None = None
    context: str | None = None
    research_notes: str | None = None
    content_html: str | None = None
    project_id: int | None = None
    deadline: str | None = None
    status: str | None = None
    autosave: bool = False
    seen: str | None = None  # the mark of the text the page had last, see text_mark


def own_essay(db, user, essay_id) -> Essay:
    e = db.get(Essay, essay_id)
    if not e or e.user_id != user.id:  # identical 404 for "missing" and "not yours" — no enumeration
        raise HTTPException(404, "Essay not found")
    return e


def text_mark(e: Essay) -> str:
    """A name for the text as it is now. A page that saves says which text it had, so nothing written elsewhere is replaced unseen."""
    return hashlib.sha256(e.content_html.encode()).hexdigest()[:16]


def essay_out(e: Essay, full=True) -> dict:
    d = {k: getattr(e, k) for k in ["id", "title", "essay_type", "category", "institution", "word_limit", "intended_major", "project_id", "deadline", "status", "created_at", "updated_at"]}
    d["word_count"] = word_count(e.content_text)
    if full:
        d.update({k: getattr(e, k) for k in ["prompt", "context", "research_notes", "content_html", "content_text"]}, mark=text_mark(e))
    else:
        d["excerpt"] = e.content_text[:180]
    return d


def _sanitize_html(h: str) -> str:
    """Allow only the tags TipTap emits; strip attributes and scripts."""
    import re
    h = re.sub(r"(?is)<(script|style|iframe|object|embed)[^>]*>.*?</\1>", "", h)
    allowed = {"p", "br", "strong", "em", "u", "s", "h1", "h2", "h3", "blockquote", "ul", "ol", "li", "mark", "code"}

    def repl(m):
        closing, tag = m.group(1), m.group(2).lower()
        return f"<{closing}{tag}>" if tag in allowed else ""
    return re.sub(r"<(/?)([a-zA-Z0-9]+)[^>]*>", repl, h)


def _check_length(text):
    lim = get_settings().max_essay_words
    if word_count(text) > lim:
        raise HTTPException(413, f"Essays are limited to {lim} words in this beta.")


@router.get("")
def list_essays(project_id: int | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = select(Essay).where(Essay.user_id == user.id)
    if project_id:
        q = q.where(Essay.project_id == project_id)
    return [essay_out(e, False) for e in db.scalars(q.order_by(Essay.updated_at.desc()))]


@router.post("")
def create_essay(body: EssayIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.category not in CATEGORIES:
        raise HTTPException(422, "Unknown category")
    html = _sanitize_html(body.content_html)
    text = html_to_text(html)
    _check_length(text)
    if body.project_id:
        from .projects import own_project
        own_project(db, user, body.project_id)
    e = Essay(user_id=user.id, **body.model_dump(exclude={"content_html"}), content_html=html, content_text=text)
    db.add(e)
    db.commit()
    if text:
        db.add(EssayVersion(essay_id=e.id, content_html=html, content_text=text, word_count=word_count(text), label="Initial draft", source="import"))
        db.commit()
    return essay_out(e)


@router.post("/upload-text")
async def upload_text(file: UploadFile = File(...), user: User = Depends(get_current_user)):
    """Extract text from an uploaded draft (DOCX, TXT, MD, PDF) without storing the file."""
    import os

    from ..knowledge.extract import extract
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in (".docx", ".txt", ".md", ".pdf"):
        raise HTTPException(415, "Upload a .docx, .txt, .md or .pdf file.")
    data = await file.read()
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(413, "Draft files are limited to 5 MB.")
    try:
        ex = extract(data, ext)
    except Exception:  # noqa: BLE001  corrupt or mislabelled files must not surface as a server error
        raise HTTPException(422, "MARGIN couldn't read this file. It may be damaged, password-protected, or not really a "
                                 f"{ext} file. Try saving it again, or paste the text instead.")
    paras = [b.text for b in ex.blocks if b.text.strip()]
    if not paras:
        raise HTTPException(422, "No text was found in this file. If it's a scanned PDF, paste the text instead (MARGIN can't read images of text here).")
    html = "".join(f"<p>{__import__('html').escape(p)}</p>" for p in paras)
    return {"content_html": html, "word_count": word_count(" ".join(paras)), "warnings": ex.warnings}


@router.get("/{essay_id}")
def get_essay(essay_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return essay_out(own_essay(db, user, essay_id))


def _grew_from(old: str, new: str) -> bool:
    """Is this the same text, written further? Not if much of it was deleted or replaced."""
    before = Counter(old.split())
    return before.total() < 6 or (before & Counter(new.split())).total() >= 0.7 * before.total()


def _in_history(db, e: Essay, html: str, text: str, autosave: bool, elsewhere: bool) -> None:
    """Put a new text into the history. Autosaves of a few minutes share a line, unless much was deleted or pasted over: then the line
    before stays as it was, so that can be undone. A text from another device that this page never saw stays too."""
    last = db.scalar(select(EssayVersion).where(EssayVersion.essay_id == e.id).order_by(EssayVersion.id.desc()).limit(1))
    if elsewhere:
        if not last or last.content_text != e.content_text:
            last = EssayVersion(essay_id=e.id, content_html=e.content_html, content_text=e.content_text, word_count=word_count(e.content_text))
            db.add(last)
        last.source, last.label = "manual", last.label or "Written on another device or in another window"
        db.flush()
    if not text:
        return
    since = last and last.created_at and (last.created_at if last.created_at.tzinfo else last.created_at.replace(tzinfo=timezone.utc))
    if (autosave and last and last.source == "autosave" and now() - since < timedelta(minutes=SNAPSHOT_MINUTES)
            and _grew_from(last.content_text, text)):
        last.content_html, last.content_text, last.word_count = html, text, word_count(text)
        return
    db.add(EssayVersion(essay_id=e.id, content_html=html, content_text=text, word_count=word_count(text), source="autosave" if autosave else "manual"))
    db.flush()
    for old in db.scalars(select(EssayVersion).where(EssayVersion.essay_id == e.id, EssayVersion.source == "autosave")
                          .order_by(EssayVersion.id.desc()).offset(SNAPSHOTS_KEPT)).all():
        db.delete(old)


@router.patch("/{essay_id}")
def update_essay(essay_id: int, body: EssayPatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    e = own_essay(db, user, essay_id)
    data = body.model_dump(exclude_unset=True, exclude={"autosave", "seen"})
    elsewhere = False
    if "category" in data and data["category"] not in CATEGORIES:
        raise HTTPException(422, "Unknown category")
    if data.get("project_id"):
        from .projects import own_project
        own_project(db, user, data["project_id"])
    if "content_html" in data:
        html = _sanitize_html(data.pop("content_html"))
        text = html_to_text(html)
        _check_length(text)
        changed = text != e.content_text
        elsewhere = bool(changed and e.content_text and body.seen and body.seen != text_mark(e))
        if changed and (text or elsewhere):
            _in_history(db, e, html, text, body.autosave, elsewhere)
        e.content_html, e.content_text = html, text
        if changed and text:
            # Mark suggestions whose passage no longer exists as stale (never silently re-apply).
            for s in db.scalars(select(Suggestion).where(Suggestion.essay_id == e.id, Suggestion.status == "pending")):
                if s.original not in text:
                    s.status = "stale"
    for k, v in data.items():
        setattr(e, k, v)
    db.commit()
    return essay_out(e) | {"elsewhere": elsewhere}


@router.delete("/{essay_id}")
def delete_essay(essay_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(own_essay(db, user, essay_id))
    db.commit()
    return {"ok": True}


@router.get("/{essay_id}/stats")
def essay_stats(essay_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    e = own_essay(db, user, essay_id)
    return analyze(e.content_text, e.word_limit) | {"rhythm": [{"words": s["words"], "text": s["text"]} for s in sentences(e.content_text)][:150]}


class VersionIn(Input):
    label: str = Field(default="", max_length=200)


@router.get("/{essay_id}/versions")
def versions(essay_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    own_essay(db, user, essay_id)
    vs = db.scalars(select(EssayVersion).where(EssayVersion.essay_id == essay_id).order_by(EssayVersion.id.desc()))
    return [{"id": v.id, "label": v.label, "source": v.source, "word_count": v.word_count, "created_at": v.created_at} for v in vs]


@router.post("/{essay_id}/versions")
def snapshot(essay_id: int, body: VersionIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    e = own_essay(db, user, essay_id)
    v = EssayVersion(essay_id=e.id, content_html=e.content_html, content_text=e.content_text, word_count=word_count(e.content_text), label=body.label or "Saved version", source="manual")
    db.add(v)
    db.commit()
    return {"id": v.id}


def _own_version(db, user, essay_id, vid) -> EssayVersion:
    own_essay(db, user, essay_id)
    v = db.get(EssayVersion, vid)
    if not v or v.essay_id != essay_id:
        raise HTTPException(404, "Version not found")
    return v


@router.get("/{essay_id}/versions/{vid}")
def get_version(essay_id: int, vid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    v = _own_version(db, user, essay_id, vid)
    return {"id": v.id, "label": v.label, "source": v.source, "content_html": v.content_html, "content_text": v.content_text, "word_count": v.word_count, "created_at": v.created_at}


@router.post("/{essay_id}/versions/{vid}/restore")
def restore_version(essay_id: int, vid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    v = _own_version(db, user, essay_id, vid)
    e = own_essay(db, user, essay_id)
    # Preserve the current text first so restoring is itself reversible.
    db.add(EssayVersion(essay_id=e.id, content_html=e.content_html, content_text=e.content_text, word_count=word_count(e.content_text), label="Before restore", source="manual"))
    e.content_html, e.content_text = v.content_html, v.content_text
    db.add(EssayVersion(essay_id=e.id, content_html=v.content_html, content_text=v.content_text, word_count=v.word_count, label=f"Restored version #{v.id}", source="manual"))
    db.commit()
    return essay_out(e)


@router.get("/{essay_id}/compare")
def compare(essay_id: int, a: int, b: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    va, vb = _own_version(db, user, essay_id, a), _own_version(db, user, essay_id, b)
    import re
    ta, tb = re.findall(r"\S+|\s+", va.content_text), re.findall(r"\S+|\s+", vb.content_text)
    ops = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=ta, b=tb, autojunk=False).get_opcodes():
        if tag == "equal":
            ops.append({"op": "equal", "text": "".join(ta[i1:i2])})
        else:
            if i2 > i1:
                ops.append({"op": "delete", "text": "".join(ta[i1:i2])})
            if j2 > j1:
                ops.append({"op": "insert", "text": "".join(tb[j1:j2])})
    return {"a": {"id": va.id, "word_count": va.word_count, "created_at": va.created_at}, "b": {"id": vb.id, "word_count": vb.word_count, "created_at": vb.created_at}, "ops": ops}


@router.get("/{essay_id}/reviews")
def essay_reviews(essay_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    own_essay(db, user, essay_id)
    rs = db.scalars(select(Review).where(Review.essay_id == essay_id).order_by(Review.id.desc()))
    return [{"id": r.id, "mode": r.mode, "status": r.status, "model": r.model, "created_at": r.created_at, "duration_ms": r.duration_ms,
             "version_id": r.version_id, "verdict": (r.result or {}).get("verdict", "")[:200]} for r in rs]


@router.get("/{essay_id}/export")
def export(essay_id: int, fmt: str = "txt", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from fastapi.responses import Response as R
    e = own_essay(db, user, essay_id)
    safe = "".join(c for c in e.title if c.isalnum() or c in " -_").strip() or "essay"
    if fmt == "docx":
        import io

        import docx
        d = docx.Document()
        d.add_heading(e.title, level=1)
        for p in e.content_text.split("\n\n"):
            d.add_paragraph(p)
        buf = io.BytesIO()
        d.save(buf)
        return R(buf.getvalue(), media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                 headers={"Content-Disposition": f'attachment; filename="{safe}.docx"'})
    return R(e.content_text, media_type="text/plain; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{safe}.txt"'})
