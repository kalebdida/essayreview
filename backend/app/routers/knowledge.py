import json
import os
import uuid

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import get_current_user, require_admin
from ..knowledge.extract import ALLOWED, ocr_available
from ..knowledge.ingest import sha256_bytes, start_processing
from ..knowledge.retrieve import search
from ..knowledge.store import get_store
from ..models import KnowledgeChunk, KnowledgeSource, User

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])
RIGHTS = ["public_domain", "open_license", "permission_granted", "user_created", "private_research", "reference_only"]


def source_out(s: KnowledgeSource) -> dict:
    return {k: getattr(s, k) for k in ["id", "title", "author", "publication", "publication_date", "source_url", "categories", "tags", "rights", "visibility",
                                        "notes", "filename", "mime", "status", "progress", "stage", "error", "warnings", "page_count", "char_count",
                                        "ocr_used", "chunk_count", "outline", "embedding_model", "created_at", "processed_at"]}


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
            "embedding_model": s.embedding_model, "vector_backend": type(get_store()).__name__}


@router.get("/sources")
def list_sources(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [source_out(s) for s in db.scalars(select(KnowledgeSource).order_by(KnowledgeSource.id.desc()))]


@router.post("/sources")
async def upload_source(file: UploadFile = File(...), title: str = Form(""), author: str = Form(""), publication: str = Form(""),
                        publication_date: str = Form(""), source_url: str = Form(""), categories: str = Form(""), tags: str = Form(""),
                        rights: str = Form("reference_only"), visibility: str = Form("shared"), notes: str = Form(""), use_ocr: bool = Form(False),
                        allow_duplicate: bool = Form(False), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    s = get_settings()
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED:
        raise HTTPException(415, f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED))}")
    data = await file.read()
    if len(data) > s.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {s.max_upload_mb} MB limit")
    if not data:
        raise HTTPException(422, "Empty file")
    if ext == ".pdf" and not data.startswith(b"%PDF"):
        raise HTTPException(422, "File does not look like a valid PDF")
    if ext == ".docx" and not data.startswith(b"PK"):
        raise HTTPException(422, "File does not look like a valid DOCX")
    digest = sha256_bytes(data)
    dup = db.scalar(select(KnowledgeSource).where(KnowledgeSource.sha256 == digest))
    if dup and not allow_duplicate:
        raise HTTPException(409, json.dumps({"message": f"This file was already uploaded as '{dup.title}' (#{dup.id}).", "duplicate_id": dup.id}))
    stored = s.upload_dir / f"{uuid.uuid4().hex}{ext}"
    stored.write_bytes(data)
    os.chmod(stored, 0o600)
    src = KnowledgeSource(**_meta(title or os.path.splitext(file.filename)[0], author, publication, publication_date, source_url, categories, tags, rights, visibility, notes),
                          filename=file.filename, file_path=str(stored), mime=ALLOWED[ext], sha256=digest, created_by=admin.id)
    db.add(src)
    db.commit()
    start_processing(src.id, use_ocr=use_ocr)
    return source_out(src)


class UrlIn(BaseModel):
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
    digest = sha256_bytes(data)
    if (dup := db.scalar(select(KnowledgeSource).where(KnowledgeSource.sha256 == digest))):
        raise HTTPException(409, json.dumps({"message": f"Already ingested as '{dup.title}' (#{dup.id}).", "duplicate_id": dup.id}))
    stored = get_settings().upload_dir / f"{uuid.uuid4().hex}.html"
    stored.write_bytes(data)
    src = KnowledgeSource(**_meta(body.title or body.url, body.author, body.publication, body.publication_date, body.url, body.categories, body.tags,
                                  body.rights, body.visibility, body.notes), filename=body.url[:300], file_path=str(stored), mime="text/html", sha256=digest, created_by=admin.id)
    db.add(src)
    db.commit()
    start_processing(src.id)
    return source_out(src)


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


class SourcePatch(BaseModel):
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
    s.status, s.progress, s.stage = "pending", 0, "Queued for reprocessing"
    db.commit()
    start_processing(sid, use_ocr=use_ocr)
    return source_out(s)


@router.post("/reindex")
def reindex_all(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    ids = list(db.scalars(select(KnowledgeSource.id).where(KnowledgeSource.status != "processing")))
    for sid in ids:
        start_processing(sid, sync=False)
    return {"queued": len(ids)}


@router.delete("/sources/{sid}")
def delete_source(sid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    s = _own(db, sid)
    get_store().delete_source(s.id)
    try:
        os.remove(s.file_path)
    except OSError:
        pass
    db.delete(s)
    db.commit()
    return {"ok": True}


@router.get("/search")
def search_kb(q: str, k: int = 8, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    res = search(db, q, min(k, 20), include_private=user.role == "admin")
    if user.role != "admin":
        res = [{**r, "text": r["text"] if r["excerpt_visible"] else ""} for r in res]
    return res


@router.get("/stats")
def kb_stats(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    by_status = dict(db.execute(select(KnowledgeSource.status, func.count()).group_by(KnowledgeSource.status)).all())
    return {"sources": sum(by_status.values()), "by_status": by_status, "chunks": db.scalar(select(func.count(KnowledgeChunk.id))), "vectors": get_store().count()}
