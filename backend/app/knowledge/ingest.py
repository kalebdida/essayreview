"""Ingestion pipeline: validate → extract → clean → chunk → embed → store. Runs in a worker thread."""
import hashlib
import threading
import traceback
from datetime import datetime, timezone
from pathlib import Path

from ..db import SessionLocal
from ..models import ErrorLog, KnowledgeChunk, KnowledgeSource
from .chunk import chunk_blocks
from .embed import embed_sync
from .extract import ALLOWED, clean_blocks, extract
from .store import get_store

_jobs: dict[int, threading.Thread] = {}


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _set(db, src, **kw):
    for k, v in kw.items():
        setattr(src, k, v)
    db.commit()


def process_source(source_id: int, use_ocr: bool = False) -> None:
    from ..config import get_settings
    db = SessionLocal()
    src = db.get(KnowledgeSource, source_id)
    if not src:
        db.close()
        return
    try:
        _set(db, src, status="processing", progress=5, stage="Validating file", error="", warnings=[])
        path = Path(src.file_path)
        ext = path.suffix.lower()
        if ext not in ALLOWED or not path.exists():
            raise ValueError(f"Unsupported or missing file: {src.filename}")
        _set(db, src, progress=15, stage="Extracting text")
        ex = extract(str(path), ext, use_ocr=use_ocr)
        raw_chars = ex.char_count
        ex = clean_blocks(ex)
        if ex.char_count == 0:
            raise ValueError("No text could be extracted. " + " ".join(ex.warnings))
        outline = [{"title": b.heading, "level": b.level, "page": b.page} for b in ex.blocks if b.heading][:500]
        _set(db, src, progress=35, stage="Chunking", page_count=ex.page_count, char_count=ex.char_count, ocr_used=ex.ocr_used,
             outline=outline, warnings=ex.warnings, title=src.title or ex.title_hint or src.filename)
        chunks = chunk_blocks(ex.blocks)
        if not chunks:
            raise ValueError("Text was extracted but produced no indexable chunks (headings only?).")
        # replace prior chunks (reprocess)
        store = get_store()
        store.delete_source(src.id)
        db.query(KnowledgeChunk).filter(KnowledgeChunk.source_id == src.id).delete()
        db.commit()
        rows = [KnowledgeChunk(source_id=src.id, idx=i, text=c.text, section=c.section, page_start=c.page_start, page_end=c.page_end,
                               token_estimate=c.tokens) for i, c in enumerate(chunks)]
        db.add_all(rows)
        db.commit()
        _set(db, src, progress=50, stage=f"Embedding {len(rows)} chunks locally", chunk_count=len(rows))
        total = len(rows)
        B = 32
        for i in range(0, total, B):
            batch = rows[i:i + B]
            vecs = embed_sync([(r.section + "\n" if r.section else "") + r.text for r in batch])
            store.upsert([str(r.id) for r in batch], vecs, [{"source_id": src.id, "chunk_idx": r.idx} for r in batch])
            _set(db, src, progress=50 + int(45 * min(total, i + B) / max(1, total)))
        warn = list(ex.warnings)
        status = "partial" if any("no extractable text" in w or "failed" in w for w in warn) else "ready"
        _set(db, src, status=status, progress=100, stage="Indexed" + (" (incomplete extraction — see warnings)" if status == "partial" else ""),
             embedding_model=get_settings().embedding_model, processed_at=datetime.now(timezone.utc),
             warnings=warn + ([f"Extracted {ex.char_count:,} characters ({raw_chars - ex.char_count:,} removed as artifacts)."] if raw_chars else []))
    except Exception as e:  # noqa: BLE001
        db.rollback()
        src = db.get(KnowledgeSource, source_id)
        _set(db, src, status="failed", stage="Failed", error=str(e)[:2000])
        db.add(ErrorLog(where=f"ingest:{source_id}", message=str(e)[:1000], detail=traceback.format_exc()[-4000:]))
        db.commit()
    finally:
        db.close()
        _jobs.pop(source_id, None)


def start_processing(source_id: int, use_ocr: bool = False, sync: bool = False):
    if sync:
        return process_source(source_id, use_ocr)
    if source_id in _jobs and _jobs[source_id].is_alive():
        return
    t = threading.Thread(target=process_source, args=(source_id, use_ocr), daemon=True)
    _jobs[source_id] = t
    t.start()
