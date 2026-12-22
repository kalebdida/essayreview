"""Upgrading a database that already has data in it must not lose any of it."""
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from app.seed.principles import RESEARCH_CARDS

BACKEND = Path(__file__).resolve().parents[1]


def test_upgrade_from_the_first_release_keeps_everything(tmp_path):
    db = tmp_path / "old.db"
    guide = tmp_path / "uploads" / "guide.md"
    guide.parent.mkdir()
    guide.write_text("# Openings\n\nA strong opening creates curiosity and points somewhere. A precise first line works best.\n")
    env = {**os.environ, "MARGIN_DATABASE_URL": f"sqlite:///{db}", "MARGIN_DATA_DIR": str(tmp_path)}

    def run(*args):
        r = subprocess.run([sys.executable, *args], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-2000:]
        return r.stdout

    run("-m", "alembic", "upgrade", "1b50005637d3")
    c = sqlite3.connect(db)

    def add(table, **v):
        for _, name, kind, notnull, default, pk in c.execute(f"pragma table_info({table})").fetchall():
            if notnull and default is None and not pk and name not in v:
                v[name] = {"INT": 0, "BOO": 0, "FLO": 0.0, "DAT": "2026-12-01 00:00:00", "JSO": "[]"}.get(kind[:3].upper(), "")
        return c.execute(f"insert into {table} ({','.join(v)}) values ({','.join('?' * len(v))})", list(v.values())).lastrowid

    user = add("users", email="a@example.com", role="admin")
    essay = add("essays", user_id=user, title="Rice")
    add("essay_versions", essay_id=essay)
    source = add("knowledge_sources", title="Guide", filename="guide.md", file_path=str(guide), mime="text/markdown", sha256="abc", status="ready",
                 rights="reference_only", visibility="students")
    add("knowledge_chunks", source_id=source, text="A strong opening creates curiosity.", section="Openings")
    add("principle_cards", name="Card", origin="suggested", source_id=source)
    add("example_essays", title="Example")
    c.commit()
    tables = ("users", "essays", "essay_versions", "knowledge_sources", "knowledge_chunks", "principle_cards", "example_essays")
    before = {t: c.execute(f"select count(*) from {t}").fetchone()[0] for t in tables}
    c.close()

    run("-m", "alembic", "upgrade", "head")
    c = sqlite3.connect(db)
    assert {t: c.execute(f"select count(*) from {t}").fetchone()[0] for t in tables} == {**before, "principle_cards": 1 + len(RESEARCH_CARDS)}
    assert c.execute("select origin, source_id from principle_cards where name = 'Card'").fetchall() == [("auto", source)]
    assert c.execute("select count(*) from principle_cards where status = 'approved' and origin = 'manual' and guidance != ''").fetchone()[0] == len(RESEARCH_CARDS)
    assert c.execute("pragma foreign_key_check").fetchall() == []
    c.close()

    # A source whose file is still on disk can be processed again.
    out = run("-c", "from app.db import SessionLocal; from app.models import KnowledgeSource; from app.knowledge import ingest\n"
                    "ingest.embed_sync = lambda texts, kind='document': [[0.1] * 8 for _ in texts]\n"
                    "db = SessionLocal(); s = db.query(KnowledgeSource).one(); ingest.process_source(db, s); print(s.status, s.chunk_count, s.error)")
    assert out.startswith("ready 1"), out
