"""Everything the supplier has taught MARGIN, as files that can be moved to another server.

A library file holds the original books and articles, the lessons read from them, and the accepted essays with what was found in
them. Loading one skips the slow part (hours of reading by the language model); only the search index is rebuilt.
It contains copyrighted and private material, so only administrators can make or load one, and it must never be published.

  python -m app.services.library save FOLDER
  python -m app.services.library load FILE [FILE ...]
"""
import io
import json
import os
import sys
import zipfile
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import JSON, func, select

from ..knowledge.extract import MAX_UNPACKED, ocr_available
from ..knowledge.ingest import load_file, sha256_bytes
from ..knowledge.study import TECHNIQUES, refresh_technique_cards
from ..models import ExampleAnnotation, ExampleEssay, KnowledgeSource, PrincipleCard, SourceFile

EXT = ".margin"
FORMAT = 1
PART_BYTES = 90 * 1024 * 1024  # stays under the upload limit; bigger libraries become several files
SOURCE_FIELDS = ("title", "author", "publication", "publication_date", "source_url", "categories", "tags", "rights", "visibility", "notes", "filename", "use_ocr", "read_note")
CARD_FIELDS = ("name", "category", "description", "problem", "guidance", "good_example", "weak_example", "source_ref", "source_label", "confidence", "status", "evidence")
ESSAY_FIELDS = ("text", "category", "prompt", "word_limit", "institution", "permission", "published", "filename", "study_note", "strengths", "weaknesses", "characteristics")
STATES = ("draft", "approved", "archived")


def essay_digest(text: str) -> str:
    return sha256_bytes(" ".join(text.lower().split()).encode())


def parts(db) -> list[list[int]]:
    """Source ids per file. Essays are small and travel in the first one, so there is always at least one part when there is anything to save."""
    out, size = [[]], 0
    for sid, n in db.execute(select(SourceFile.source_id, func.length(SourceFile.data)).join(KnowledgeSource, KnowledgeSource.id == SourceFile.source_id)
                             .where(KnowledgeSource.status != "failed").order_by(SourceFile.source_id)):
        if out[-1] and size + n > PART_BYTES:
            out.append([])
            size = 0
        out[-1].append(sid)
        size += n
    if out == [[]] and not db.scalar(select(ExampleEssay.id).where(ExampleEssay.accepted.is_(True)).limit(1)):
        return []
    return out


def save(db, part: int = 0) -> bytes:
    ids = parts(db)[part]
    pick = lambda row, fields: {f: getattr(row, f) for f in fields}  # noqa: E731
    buf = io.BytesIO()
    book = {"margin_library": FORMAT, "sources": [], "essays": []}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for sid in ids:
            s = db.get(KnowledgeSource, sid)
            data, ext = load_file(db, s)
            z.writestr(f"files/{sid}{ext}", data)
            cards = db.scalars(select(PrincipleCard).where(PrincipleCard.source_id == sid, PrincipleCard.origin == "auto").order_by(PrincipleCard.id))
            book["sources"].append(pick(s, SOURCE_FIELDS) | {"file": f"files/{sid}{ext}", "read": s.read_status == "done", "cards": [pick(c, CARD_FIELDS) for c in cards]})
        for e in db.scalars(select(ExampleEssay).where(ExampleEssay.accepted.is_(True)).order_by(ExampleEssay.id)) if part == 0 else ():
            marks = db.scalars(select(ExampleAnnotation).where(ExampleAnnotation.example_id == e.id, ExampleAnnotation.kind == "technique").order_by(ExampleAnnotation.start))
            book["essays"].append(pick(e, ESSAY_FIELDS) | {"studied": e.study_status == "done", "techniques": e.techniques or [],
                                                           "marks": [{"start": m.start, "end": m.end, "quote": m.quote, "note": m.note} for m in marks]})
        z.writestr("library.json", json.dumps(book, ensure_ascii=False))
    return buf.getvalue()


def _clean(model, given: dict, fields) -> dict:
    """Only known fields, of the right type, cut to what the column holds."""
    out = {}
    for f in fields:
        col, v = model.__table__.columns[f].type, given.get(f)
        want = list if isinstance(col, JSON) else col.python_type
        if type(v) is want:
            out[f] = v[:col.length] if want is str and col.length else v
    return out


def load(db, data: bytes, user_id: int | None) -> dict:
    """Add a library file. What is already here stays as it is, so loading the same file twice changes nothing."""
    from ..routers.knowledge import RIGHTS
    from ..routers.supply import add_source, check_file
    bad = HTTPException(422, "This isn't a MARGIN library file, or it is damaged.")
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        if sum(i.file_size for i in z.infolist()) > MAX_UNPACKED:
            raise HTTPException(413, "That library file is too large.")
        book = json.loads(z.read("library.json"))
        version, sources, essays = book["margin_library"], book["sources"], book["essays"]
    except (zipfile.BadZipFile, KeyError, ValueError, TypeError) as e:
        raise bad from e
    if version != FORMAT:
        raise HTTPException(422, "This library file was made by a different version of MARGIN. Update this server first.")
    if not all(isinstance(x, dict) for x in [*sources, *essays]):
        raise bad
    done = {"sources": 0, "lessons": 0, "essays": 0, "skipped": 0, "problems": []}
    known = {(c.name, c.guidance) for c in db.scalars(select(PrincipleCard))}
    for s in sources:
        f = _clean(KnowledgeSource, s, SOURCE_FIELDS)
        name = f.pop("filename", "")
        try:
            blob = z.read(str(s.get("file")))
            ext = check_file(name, blob)
        except HTTPException as e:
            done["problems"].append(f"{name or 'A file'}: {e.detail}")
            continue
        except (KeyError, zipfile.BadZipFile):
            done["problems"].append(f"{name or 'A file'}: missing or damaged in the library file.")
            continue
        read = s.get("read") is True
        src = db.scalar(select(KnowledgeSource).where(KnowledgeSource.sha256 == sha256_bytes(blob)))
        if src and (src.read_status == "done" or not read):
            done["skipped"] += 1
            continue
        if src:  # here already but not read yet: take the finished reading
            src.read_status, src.read_note = "done", f.get("read_note", "")
        else:
            if f.get("rights") not in RIGHTS:
                f["rights"] = "private_research"  # the strictest setting
            if f.get("visibility") not in ("shared", "admin_only"):
                f["visibility"] = "admin_only"
            f["use_ocr"] = bool(f.get("use_ocr")) and ocr_available()
            src = add_source(db, name, blob, ext, user_id, read_status="done" if read else "pending", **f)
            done["sources"] += 1
        for c in s.get("cards") or []:
            c = _clean(PrincipleCard, c, CARD_FIELDS) if isinstance(c, dict) else {}
            if not c.get("name") or not c.get("guidance") or (c["name"], c["guidance"]) in known:
                continue
            known.add((c["name"], c["guidance"]))
            c["status"] = c["status"] if c.get("status") in STATES else "draft"
            db.add(PrincipleCard(**c, source_id=src.id, origin="auto"))
            done["lessons"] += c["status"] == "approved"
        db.commit()
    for e in essays:
        f = _clean(ExampleEssay, e, ESSAY_FIELDS)
        if len(f.get("text", "").split()) < 20:
            continue
        digest = essay_digest(f["text"])
        if db.scalar(select(ExampleEssay.id).where(ExampleEssay.sha256 == digest).limit(1)):
            done["skipped"] += 1
            continue
        if f.get("permission") != "permission_granted":  # without the writer's yes an essay is studied, never shown
            f |= {"permission": "private_study", "published": False}
        row = ExampleEssay(**f, title="Accepted essay", accepted=True, sha256=digest, study_status="done" if e.get("studied") is True else "pending",
                           techniques=[t for t in e.get("techniques") or [] if isinstance(t, str) and t in TECHNIQUES])
        db.add(row)
        db.flush()
        row.title = f"Accepted essay {row.id}"
        for m in e.get("marks") or []:
            if isinstance(m, dict) and isinstance(m.get("quote"), str) and m["quote"] and isinstance(m.get("start"), int) and m["start"] >= 0 \
                    and row.text[m["start"]:m["start"] + len(m["quote"])] == m["quote"]:
                db.add(ExampleAnnotation(example_id=row.id, start=m["start"], end=m["start"] + len(m["quote"]), quote=m["quote"], note=str(m.get("note", "")), kind="technique"))
        done["essays"] += 1
    db.commit()
    refresh_technique_cards(db)
    return done


def main(argv: list[str]) -> int:
    from ..db import SessionLocal
    if len(argv) < 2 or argv[0] not in ("save", "load"):
        print(__doc__)
        return 2
    with SessionLocal() as db:
        if argv[0] == "save":
            Path(argv[1]).mkdir(parents=True, exist_ok=True)
            n = len(parts(db))
            for i in range(n):
                path = Path(argv[1]) / file_name(i, n)
                path.touch(mode=0o600)
                path.write_bytes(save(db, i))
                print(f"{path} ({os.path.getsize(path) / 1024 / 1024:.1f} MB)")
            if not n:
                print("There is nothing to save yet.")
        else:
            for p in argv[1:]:
                print(p, load(db, Path(p).read_bytes(), None))
    return 0


def file_name(i: int, n: int) -> str:
    return "margin-library" + (f"-{i + 1}-of-{n}" if n > 1 else "") + EXT


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
