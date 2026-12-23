"""Ingestion pipeline: load → extract → clean → chunk → embed → store. Called by the background worker, one source at a time."""
import hashlib
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from ..config import get_settings
from ..llm.base import LLMUnavailable
from ..llm.budget import BudgetReached
from ..models import ErrorLog, KnowledgeChunk, KnowledgeSource, SourceFile
from .chunk import chunk_blocks
from .embed import embed_sync
from .extract import ALLOWED, clean_blocks, extract
from .metadata import filename_title, guess
from .store import get_store


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _set(db, src, **kw):
    for k, v in kw.items():
        setattr(src, k, v)
    db.commit()


def load_file(db, src) -> tuple[bytes, str]:
    ext = Path(src.file_path or src.filename).suffix.lower() or ".html"
    f = db.get(SourceFile, src.id)
    if f:
        data = f.data
        db.expunge(f)  # don't hold a whole book in the session
        return data, ext
    path = Path(src.file_path) if src.file_path else None  # sources added before files moved into the database
    if ext not in ALLOWED or path is None or not path.exists():
        raise ValueError(f"The original file for '{src.filename}' is missing. Send it again.")
    return path.read_bytes(), ext


def process_source(db, src: KnowledgeSource) -> None:
    source_id = src.id
    try:
        _set(db, src, status="processing", progress=5, stage="Opening the file", error="", warnings=[])
        data, ext = load_file(db, src)
        _set(db, src, progress=15, stage="Extracting text")
        ex = extract(data, ext, use_ocr=src.use_ocr)
        raw_chars = ex.char_count
        ex = clean_blocks(ex)
        if ex.char_count == 0:
            raise ValueError("No text could be extracted. " + " ".join(ex.warnings))
        title, author = guess(ex, src.filename)
        outline = [{"title": b.heading, "level": b.level, "page": b.page} for b in ex.blocks if b.heading][:500]
        _set(db, src, progress=35, stage="Chunking", page_count=ex.page_count, char_count=ex.char_count, ocr_used=ex.ocr_used, outline=outline,
             warnings=ex.warnings, title=title if src.title in ("", filename_title(src.filename)) else src.title, author=src.author or author)
        chunks = chunk_blocks(ex.blocks)
        if not chunks:
            raise ValueError("Text was extracted but produced no indexable chunks (headings only?).")
        # First everything new, then the exchange: a book that is indexed again stays in use, however long the embedding model lets it wait.
        total, B = len(chunks), 32
        _set(db, src, progress=50, stage=f"Indexing {total} passages")
        vectors = []
        for i in range(0, total, B):
            vectors += [np.asarray(v, dtype=np.float32) for v in embed_sync([(c.section + "\n" if c.section else "") + c.text for c in chunks[i:i + B]])]
            _set(db, src, progress=50 + int(40 * min(total, i + B) / total))
        store = get_store()
        store.delete_source(src.id)
        db.query(KnowledgeChunk).filter(KnowledgeChunk.source_id == src.id).delete()
        rows = [KnowledgeChunk(source_id=src.id, idx=i, text=c.text, section=c.section, page_start=c.page_start, page_end=c.page_end,
                               token_estimate=c.tokens) for i, c in enumerate(chunks)]
        db.add_all(rows)
        src.chunk_count = total
        db.commit()
        for i in range(0, total, B):
            store.upsert([str(r.id) for r in rows[i:i + B]], [v.tolist() for v in vectors[i:i + B]], [{"source_id": src.id, "chunk_idx": r.idx} for r in rows[i:i + B]])
        warn = list(ex.warnings)
        status = "partial" if any("no extractable text" in w or "failed" in w for w in warn) else "ready"
        _set(db, src, status=status, progress=100, stage="Indexed" + (" (incomplete extraction; see warnings)" if status == "partial" else ""),
             embedding_model=get_settings().embedder[1], processed_at=datetime.now(timezone.utc), read_pos=0,
             warnings=warn + ([f"Extracted {ex.char_count:,} characters ({raw_chars - ex.char_count:,} removed as artifacts)."] if raw_chars else []))
    except LLMUnavailable as e:  # the embedding model is restarting or missing, or its allowance is used up: keep the file queued
        db.rollback()
        _set(db, src, status="pending", progress=0, stage="Waiting for the next AI allowance" if isinstance(e, BudgetReached) else "Waiting for the language model to start")
        raise
    except Exception as e:  # noqa: BLE001
        db.rollback()
        src = db.get(KnowledgeSource, source_id)
        if src is None:  # deleted while it was being processed
            return
        _set(db, src, status="failed", stage="Failed", error=str(e)[:2000])
        db.add(ErrorLog(where=f"ingest:{source_id}", message=str(e)[:1000], detail=traceback.format_exc()[-4000:]))
        db.commit()
