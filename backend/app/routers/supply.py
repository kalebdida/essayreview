"""The supplier inbox: drop raw files, the system does the rest.

Books and articles are indexed, then read end to end by the local model. Accepted essays are split up and studied for technique."""
import hashlib
import io
import json
import os
import secrets
import zipfile

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import require_admin
from ..knowledge.extract import ALLOWED, IMAGES, MAX_UNPACKED, clean_blocks, extract, ocr_available
from ..knowledge.ingest import sha256_bytes
from ..knowledge.metadata import filename_title
from ..knowledge.study import MIN_ESSAYS, guess_category, split_essays
from ..models import ExampleEssay, KnowledgeChunk, KnowledgeSource, PrincipleCard, SourceFile, User, now
from ..services import library, worker

router = APIRouter(prefix="/api/supply", tags=["supply"])
KINDS = ("reading", "essays")
CONVERT = {".mobi": "EPUB or PDF", ".azw": "EPUB or PDF", ".azw3": "EPUB or PDF", ".doc": "DOCX or PDF", ".rtf": "DOCX or PDF", ".pages": "DOCX or PDF",
           ".odt": "DOCX or PDF", ".djvu": "PDF", ".heic": "JPG or PDF"}
MAX_ZIP_FILES = 300


def check_file(name: str, data: bytes) -> str:
    """Validate one file and return its extension. Raises HTTPException with a message the supplier can act on."""
    ext = os.path.splitext(name or "")[1].lower()
    if ext in CONVERT:
        raise HTTPException(415, f"{ext} files can't be read directly. Save it as {CONVERT[ext]} and send that.")
    if ext not in ALLOWED:
        raise HTTPException(415, f"Unsupported file type '{ext or 'none'}'. Allowed: {', '.join(sorted(ALLOWED))}")
    s = get_settings()
    if len(data) > s.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {s.max_upload_mb} MB limit")
    if not data:
        raise HTTPException(422, "Empty file")
    magic = {".pdf": b"%PDF", ".docx": b"PK", ".epub": b"PK", ".png": b"\x89PNG", ".jpg": b"\xff\xd8", ".jpeg": b"\xff\xd8"}.get(ext)
    if magic and not data[:1024].lstrip().startswith(magic):
        raise HTTPException(422, f"File does not look like a valid {ext[1:].upper()}")
    if ext in IMAGES and not ocr_available():
        raise HTTPException(422, "Photos need text recognition (tesseract), which isn't installed on this server.")
    return ext


def add_source(db: Session, name: str, data: bytes, ext: str, user_id: int, **fields) -> KnowledgeSource:
    """Store a file and queue it for indexing. Raises 409 when the same file is already there."""
    digest = sha256_bytes(data)
    dup = db.scalar(select(KnowledgeSource).where(KnowledgeSource.sha256 == digest))
    if dup:
        raise HTTPException(409, json.dumps({"message": f"This file was already uploaded as '{dup.title}' (#{dup.id}).", "duplicate_id": dup.id}))
    fields.setdefault("title", filename_title(name))
    src = KnowledgeSource(**fields, filename=name[-300:], mime=ALLOWED[ext], sha256=digest, created_by=user_id)
    db.add(src)
    db.flush()
    db.add(SourceFile(source_id=src.id, data=data))
    db.commit()
    db.expire_all()  # release the file's bytes
    worker.wake()
    return src


def unzip(data: bytes) -> list[tuple[str, bytes]]:
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise HTTPException(422, "This ZIP file can't be opened.") from e
    infos = [i for i in z.infolist() if not i.is_dir() and "__MACOSX" not in i.filename and not os.path.basename(i.filename).startswith(".")]
    if len(infos) > MAX_ZIP_FILES or sum(i.file_size for i in infos) > MAX_UNPACKED:
        raise HTTPException(413, f"That ZIP is too large: up to {MAX_ZIP_FILES} files and {MAX_UNPACKED // 1024 // 1024} MB unpacked. Split it into smaller ones.")
    if any(i.flag_bits & 1 for i in infos):
        raise HTTPException(422, "That ZIP is password-protected. Send it without a password.")
    return [(i.filename, z.read(i)) for i in infos]


def add_essays(db: Session, name: str, data: bytes, ext: str, may_show: bool) -> tuple[int, list[str]]:
    try:
        ex = extract(data, ext, use_ocr=ocr_available())
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    except Exception as e:  # noqa: BLE001  damaged files raise library-specific errors
        raise HTTPException(422, "This file couldn't be opened. It may be damaged.") from e
    essays, notes = split_essays(clean_blocks(ex) if ex.page_count else ex)
    added = 0
    for item in essays:
        digest = library.essay_digest(item["text"])
        if db.scalar(select(ExampleEssay.id).where(ExampleEssay.sha256 == digest).limit(1)):
            notes.append("Skipped an essay that is already in the library.")
            continue
        e = ExampleEssay(title="Accepted essay", text=item["text"], prompt=item["prompt"], category=guess_category(item["prompt"], item["heading"], name),
                         permission="permission_granted" if may_show else "private_study", published=may_show, accepted=True, sha256=digest,
                         filename=name[-300:], study_status="pending")
        db.add(e)
        db.flush()
        # Never the file name or heading: those often carry the student's name.
        e.title = f"Accepted essay {e.id}"
        added += 1
    db.commit()
    worker.wake()
    if not added and not notes:
        notes.append("No essay text was found in this file.")
    return added, notes


@router.post("")
async def supply(file: UploadFile = File(...), kind: str = Form("reading"), may_show: bool = Form(False),
                 admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Accept one file (or a ZIP of many). Every file gets its own result, so one bad file never blocks the rest."""
    if kind not in KINDS:
        raise HTTPException(422, f"kind must be one of {KINDS}")
    data = await file.read()
    name = file.filename or "file"
    if name.lower().endswith(library.EXT):
        if len(data) > get_settings().max_upload_mb * 1024 * 1024:
            raise HTTPException(413, f"File exceeds {get_settings().max_upload_mb} MB limit")
        got = await run_in_threadpool(library.load, db, data, admin.id)
        worker.wake()
        notes = [f"Loaded. Books and articles: {got['sources']}. Lessons: {got['lessons']}. Accepted essays: {got['essays']}. Already here: {got['skipped']}.", *got["problems"]]
        return {"results": [{"file": name, "ok": any(got[k] for k in ("sources", "lessons", "essays", "skipped")), "message": " ".join(notes)}]}
    if name.lower().endswith(".zip"):
        if len(data) > get_settings().max_upload_mb * 1024 * 1024:
            raise HTTPException(413, f"File exceeds {get_settings().max_upload_mb} MB limit")
        files = await run_in_threadpool(unzip, data)
        if not files:
            raise HTTPException(422, "That ZIP is empty.")
    else:
        files = [(name, data)]
    results = []
    for n, d in files:
        base = os.path.basename(n)
        try:
            ext = check_file(base, d)
            if kind == "essays":
                added, notes = await run_in_threadpool(add_essays, db, base, d, ext, may_show)
                results.append({"file": base, "ok": added > 0, "essays": added, "message": " ".join(notes)})
            else:
                src = await run_in_threadpool(lambda: add_source(db, base, d, ext, admin.id, rights="reference_only", use_ocr=ocr_available(), read_status="pending"))
                results.append({"file": base, "ok": True, "source_id": src.id, "message": ""})
        except HTTPException as e:
            db.rollback()
            msg = str(e.detail)
            if e.status_code == 409:
                msg = "Already sent before; skipped."
            results.append({"file": base, "ok": False, "message": msg})
    return {"results": results}


@router.post("/library")
async def load_library(file: UploadFile = File(...), x_library_token: str = Header(""), db: Session = Depends(get_db)):
    """Fill a new server before its owner has signed up. Works only while MARGIN_LIBRARY_TOKEN_SHA256 is set, and only with the token it belongs to."""
    want = get_settings().library_token_sha256.strip().lower()
    if len(want) != 64 or not secrets.compare_digest(hashlib.sha256(x_library_token.encode()).hexdigest(), want):
        raise HTTPException(404, "Not Found")
    got = await run_in_threadpool(library.load, db, await file.read(), None)
    worker.wake()
    return got


def _progress(db, s: KnowledgeSource, waiting_rank: dict[int, int]) -> dict:
    """One plain sentence about where a source is, plus a 0-100 figure for the bar."""
    if s.status == "failed":
        return {"state": "failed", "percent": 100, "message": s.error}
    if s.status == "pending":
        return {"state": "waiting", "percent": 0, "message": s.stage if s.stage.startswith("Waiting") else "Waiting to be opened"}
    if s.status == "processing":
        return {"state": "working", "percent": s.progress // 5, "message": s.stage}
    if s.read_status == "pending":
        pct = 20 + int(80 * s.read_pos / max(1, s.chunk_count))
        if waiting_rank.get(s.id, 0) > 0 and s.read_pos == 0:
            return {"state": "waiting", "percent": pct, "message": s.read_note or "Searchable now. Waiting to be read"}
        return {"state": "working", "percent": pct, "message": s.read_note or f"Reading, {100 * s.read_pos // max(1, s.chunk_count)}% through"}
    if s.read_status == "failed":
        return {"state": "failed", "percent": 100, "message": s.read_note}
    return {"state": "done", "percent": 100, "message": s.read_note or "Indexed"}


@router.get("/library")
def save_library(part: int = 1, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Everything learned so far, to load on another server by dropping it into the same inbox."""
    n = len(library.parts(db))
    if not 1 <= part <= n:
        raise HTTPException(404, "There is nothing to save yet." if not n else "No such part")
    return Response(library.save(db, part - 1), media_type="application/octet-stream",
                    headers={"Content-Disposition": f'attachment; filename="{library.file_name(part - 1, n)}"', "Cache-Control": "no-store"})


@router.get("")
def inbox(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    sources = list(db.scalars(select(KnowledgeSource).order_by(KnowledgeSource.id.desc())))
    reading = sorted(s.id for s in sources if s.read_status == "pending" and s.status in ("ready", "partial"))
    rank = {sid: i for i, sid in enumerate(reading)}
    cards = {}
    for sid, status, n in db.execute(select(PrincipleCard.source_id, PrincipleCard.status, func.count()).where(PrincipleCard.origin == "auto")
                                     .group_by(PrincipleCard.source_id, PrincipleCard.status)):
        cards.setdefault(sid, {})[status] = n
    essays = list(db.scalars(select(ExampleEssay).where(ExampleEssay.accepted.is_(True)).order_by(ExampleEssay.id.desc())))
    return {
        "sources": [{"id": s.id, "title": s.title, "author": s.author, "filename": s.filename, "pages": s.page_count, "partial": s.status == "partial",
                     "warnings": s.warnings if s.status == "partial" else [], "lessons": cards.get(s.id, {}).get("approved", 0), "drafts": cards.get(s.id, {}).get("draft", 0),
                     **_progress(db, s, rank)} for s in sources],
        "essays": [{"id": e.id, "title": e.title, "filename": e.filename, "words": len(e.text.split()), "category": e.category, "published": e.published,
                    "techniques": len(e.techniques or []), "state": {"pending": "waiting", "failed": "failed"}.get(e.study_status, "done"),
                    "message": e.study_note} for e in essays],
        "essay_lessons": [{"name": c.name, "label": c.source_label} for c in db.scalars(select(PrincipleCard).where(PrincipleCard.origin == "essays", PrincipleCard.status == "approved"))],
        "min_essays": MIN_ESSAYS, "ai_waiting": get_settings().ai_to_connect,
        "limits": {"max_mb": get_settings().max_upload_mb, "extensions": sorted(ALLOWED) + [".zip", library.EXT], "ocr": ocr_available()},
        "library_parts": len(library.parts(db)),
        "passages": db.scalar(select(func.count(KnowledgeChunk.id))),
    }


@router.post("/sources/{sid}/read")
def read_again(sid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Read a source, or go on where an error stopped it. One that was read before is read from the start, and its old lessons stay until the new ones are complete."""
    s = db.get(KnowledgeSource, sid)
    if not s:
        raise HTTPException(404, "Source not found")
    if s.status == "failed":
        s.status, s.progress, s.error = "pending", 0, ""
    if s.read_status == "done":
        s.read_pos, s.read_again_at = 0, now()
    s.read_status, s.read_note = "pending", ""
    db.commit()
    worker.wake()
    return {"ok": True}


@router.post("/essays/{eid}/study")
def study_again(eid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    e = db.get(ExampleEssay, eid)
    if not e:
        raise HTTPException(404, "Essay not found")
    e.study_status, e.study_note = "pending", ""
    db.commit()
    worker.wake()
    return {"ok": True}
