from pathlib import Path

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import get_current_user, require_admin
from ..inputs import Input
from ..knowledge.ask import ask
from ..knowledge.credits import owners
from ..knowledge.extract import ALLOWED, ocr_available
from ..knowledge.metadata import filename_title
from ..knowledge.retrieve import search, visible_source_ids
from ..knowledge.store import get_store
from ..llm import budget
from ..llm.registry import active_model
from ..models import KnowledgeChunk, KnowledgeSource, PrincipleCard, User
from ..services import worker
from ..services.asking import asking, may_ask
from ..services.quota import log
from .supply import add_source, check_file

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])
RIGHTS = ["public_domain", "open_license", "permission_granted", "user_created", "private_research", "reference_only"]


def source_out(s: KnowledgeSource) -> dict:
    return {k: getattr(s, k) for k in ["id", "title", "author", "publication", "publication_date", "source_url", "categories", "tags", "rights", "visibility",
                                        "notes", "filename", "mime", "status", "progress", "stage", "error", "warnings", "page_count", "char_count",
                                        "ocr_used", "chunk_count", "outline", "embedding_model", "read_status", "read_note", "read_pos", "created_at", "processed_at"]}


def _meta(title, author, publication, publication_date, source_url, categories, tags, rights, visibility, notes):
    if rights not in RIGHTS:
        raise HTTPException(422, f"Usage rights must be one of {RIGHTS}")
    if visibility not in ("shared", "admin_only"):
        raise HTTPException(422, "Visibility must be shared or admin_only")
    if rights == "private_research":
        visibility = "admin_only"
    split = lambda v: [x.strip() for x in (v or "").split(",") if x.strip()]  # noqa: E731
    return dict(title=title.strip(), author=author, publication=publication, publication_date=publication_date, source_url=source_url,
                categories=split(categories), tags=split(tags), rights=rights, visibility=visibility, notes=notes)


@router.get("/capabilities")
def capabilities(admin: User = Depends(require_admin)):
    s = get_settings()
    return {"allowed_extensions": sorted(ALLOWED), "max_upload_mb": s.max_upload_mb, "ocr_available": ocr_available(), "rights": RIGHTS,
            "embedding_model": s.embedder[1], "vector_backend": type(get_store()).__name__}


@router.get("/sources")
def list_sources(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [source_out(s) for s in db.scalars(select(KnowledgeSource).order_by(KnowledgeSource.id.desc()))]


@router.post("/sources")
async def upload_source(file: UploadFile = File(...), title: str = Form(""), author: str = Form(""), publication: str = Form(""),
                        publication_date: str = Form(""), source_url: str = Form(""), categories: str = Form(""), tags: str = Form(""),
                        rights: str = Form("reference_only"), visibility: str = Form("shared"), notes: str = Form(""), use_ocr: bool = Form(False),
                        admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    name, data = file.filename or "file", await file.read()
    ext = check_file(name, data)
    fields = _meta(title or filename_title(name), author, publication, publication_date, source_url, categories, tags, rights, visibility, notes)
    return source_out(add_source(db, name, data, ext, admin.id, use_ocr=use_ocr, **fields))


class UrlIn(Input):
    url: str
    title: str = ""
    author: str = ""
    publication: str = ""
    publication_date: str = ""
    categories: str = ""
    tags: str = ""
    rights: str = "reference_only"
    visibility: str = "shared"
    notes: str = ""
    permission_confirmed: bool = False


@router.post("/sources/url")
async def ingest_url(body: UrlIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Fetch a single article page the administrator has confirmed they may use. Respects robots.txt; no crawling."""
    if not body.permission_confirmed:
        raise HTTPException(422, "Confirm that you have permission to use this article.")
    if not body.url.startswith(("http://", "https://")):
        raise HTTPException(422, "URL must start with http:// or https://")
    from urllib.parse import urlparse
    from urllib.robotparser import RobotFileParser
    pu = urlparse(body.url)
    if pu.hostname in ("localhost", "127.0.0.1", "0.0.0.0") or (pu.hostname or "").startswith(("10.", "192.168.", "169.254.")):
        raise HTTPException(422, "Local and private network addresses are not allowed.")
    ua = "MarginAI-KnowledgeIngest/1.0"
    async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers={"User-Agent": ua}) as c:
        try:
            rb = await c.get(f"{pu.scheme}://{pu.netloc}/robots.txt")
            if rb.status_code == 200:
                rp = RobotFileParser()
                rp.parse(rb.text.splitlines())
                if not rp.can_fetch(ua, body.url):
                    raise HTTPException(403, "This site's robots.txt disallows automated fetching of that page.")
            r = await c.get(body.url)
        except httpx.HTTPError as e:
            raise HTTPException(502, f"Could not fetch URL: {e}") from e
    if r.status_code in (401, 402, 403):
        raise HTTPException(403, "The page requires login or payment. Paywalled/private content can't be ingested.")
    if r.status_code >= 400:
        raise HTTPException(502, f"The page returned HTTP {r.status_code}")
    if "html" not in r.headers.get("content-type", ""):
        raise HTTPException(415, "URL ingestion supports HTML articles. Download PDFs and upload them as files.")
    data = r.content[: get_settings().max_upload_mb * 1024 * 1024]
    fields = _meta(body.title or body.url, body.author, body.publication, body.publication_date, body.url, body.categories, body.tags,
                   body.rights, body.visibility, body.notes)
    return source_out(add_source(db, body.url, data, ".html", admin.id, **fields))


def _own(db, sid):
    s = db.get(KnowledgeSource, sid)
    if not s:
        raise HTTPException(404, "Source not found")
    return s


@router.get("/sources/{sid}")
def get_source(sid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return source_out(_own(db, sid))


@router.get("/sources/{sid}/chunks")
def get_chunks(sid: int, offset: int = 0, limit: int = 50, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    _own(db, sid)
    total = db.scalar(select(func.count(KnowledgeChunk.id)).where(KnowledgeChunk.source_id == sid))
    rows = db.scalars(select(KnowledgeChunk).where(KnowledgeChunk.source_id == sid).order_by(KnowledgeChunk.idx).offset(offset).limit(min(limit, 200)))
    return {"total": total, "chunks": [{"id": c.id, "idx": c.idx, "text": c.text, "section": c.section, "page_start": c.page_start, "page_end": c.page_end,
                                        "tokens": c.token_estimate} for c in rows]}


class SourcePatch(Input):
    title: str | None = None
    author: str | None = None
    publication: str | None = None
    publication_date: str | None = None
    source_url: str | None = None
    categories: list[str] | None = None
    tags: list[str] | None = None
    rights: str | None = None
    visibility: str | None = None
    notes: str | None = None


@router.patch("/sources/{sid}")
def patch_source(sid: int, body: SourcePatch, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    s = _own(db, sid)
    data = body.model_dump(exclude_unset=True)
    if "rights" in data and data["rights"] not in RIGHTS:
        raise HTTPException(422, "Invalid rights value")
    for k, v in data.items():
        setattr(s, k, v)
    if s.rights == "private_research":
        s.visibility = "admin_only"
    db.commit()
    return source_out(s)


@router.post("/sources/{sid}/reprocess")
def reprocess(sid: int, use_ocr: bool = False, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    s = _own(db, sid)
    s.status, s.progress, s.stage, s.use_ocr = "pending", 0, "Queued for reprocessing", use_ocr
    db.commit()
    worker.wake()
    return source_out(s)


@router.post("/reindex")
def reindex_all(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(KnowledgeSource).where(KnowledgeSource.status != "processing")))
    for s in rows:
        s.status, s.progress, s.stage = "pending", 0, "Queued for reprocessing"
    db.commit()
    worker.wake()
    return {"queued": len(rows)}


@router.delete("/sources/{sid}")
def delete_source(sid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    s = _own(db, sid)
    get_store().delete_source(s.id)
    if s.file_path:  # sources added before files moved into the database
        Path(s.file_path).unlink(missing_ok=True)
    # What the system learned from this source goes with it; cards a person wrote stay.
    db.query(PrincipleCard).filter(PrincipleCard.source_id == s.id, PrincipleCard.origin == "auto").delete()
    db.delete(s)
    db.commit()
    return {"ok": True}


def _shown(passages: list[dict], admin: bool) -> list[dict]:
    """Where to look. The words themselves only for the owner, and for everyone if the source's rights allow it."""
    return passages if admin else [{**r, "text": r["text"] if r["excerpt_visible"] else ""} for r in passages]


@router.get("/search")
def search_kb(q: str, k: int = 8, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    admin = user.role == "admin"
    return _shown(search(db, q, min(k, 20), include_private=admin), admin)


@router.get("/shelf")
def shelf(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The books and articles that reviews and answers draw on, as they stand on the library's shelf."""
    return [{"id": s.id, "title": s.title, "author": s.author, "pages": s.page_count}
            for s in db.scalars(select(KnowledgeSource).where(KnowledgeSource.id.in_(visible_source_ids(db, user.role == "admin"))).order_by(KnowledgeSource.id))]


@router.get("/credits")
def credits_page(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Whose the books and articles are. Everyone sees the same list: the administrator's own notes aren't in it."""
    return owners(db)


class Question(Input):
    question: str = Field(min_length=3, max_length=300)
    books: list[int] = Field(default=[], max_length=50)  # none: all of them


@router.post("/ask")
async def ask_the_library(body: Question, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """A question about writing, answered from the library in new words. Neither the question nor the answer is kept."""
    most, admin, model = get_settings().questions_per_day, user.role == "admin", active_model(db)
    may_ask(db, user, "question", most, f"You've asked {most} questions in the last 24 hours, which is the most for now.")
    if get_settings().hosted and not budget.plenty():
        raise HTTPException(503, "What is left of the AI's allowance is kept for reviews at the moment, so MARGIN can't write an answer.")
    uid = user.id
    log(db, uid, "question")  # that one was asked, not what; and with that the connection to the database is free while the AI writes
    with asking(uid):
        got = await ask(body.question.strip(), model, include_private=admin, books=body.books)
    return got | {"places": _shown(got["places"], admin)}


@router.get("/stats")
def kb_stats(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    by_status = dict(db.execute(select(KnowledgeSource.status, func.count()).group_by(KnowledgeSource.status)).all())
    return {"sources": sum(by_status.values()), "by_status": by_status, "chunks": db.scalar(select(func.count(KnowledgeChunk.id))), "vectors": get_store().count()}
