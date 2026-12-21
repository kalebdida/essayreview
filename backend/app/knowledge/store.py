"""Vector store. pgvector inside PostgreSQL in production; Chroma (or plain numpy files) next to SQLite in development."""
import json
import logging
import threading

import numpy as np
from sqlalchemy import text

from ..config import get_settings
from ..db import engine

log = logging.getLogger("margin.knowledge")

_lock = threading.Lock()
_store = None


class PgVectorStore:
    """Vectors live beside the chunks they belong to, so deleting a source removes them too (foreign key).

    Exact nearest-neighbour scan: always finds the true best matches even with a source filter. Add an HNSW index
    when the library passes roughly 100,000 chunks (hundreds of books)."""
    def __init__(self):
        with engine.begin() as c:
            c.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            c.execute(text("CREATE TABLE IF NOT EXISTS knowledge_vectors (chunk_id integer PRIMARY KEY REFERENCES knowledge_chunks(id) "
                           "ON DELETE CASCADE, source_id integer NOT NULL, embedding vector NOT NULL)"))
            c.execute(text("CREATE INDEX IF NOT EXISTS ix_knowledge_vectors_source ON knowledge_vectors (source_id)"))

    def upsert(self, ids, vectors, metas):
        rows = [{"i": int(i), "s": m["source_id"], "v": _lit(v)} for i, v, m in zip(ids, vectors, metas)]
        with engine.begin() as c:
            c.execute(text("INSERT INTO knowledge_vectors VALUES (:i, :s, CAST(:v AS vector)) "
                           "ON CONFLICT (chunk_id) DO UPDATE SET embedding = excluded.embedding, source_id = excluded.source_id"), rows)

    def delete_source(self, source_id: int):
        with engine.begin() as c:
            c.execute(text("DELETE FROM knowledge_vectors WHERE source_id = :s"), {"s": source_id})

    def query(self, vector, k: int, source_ids: list[int] | None = None):
        where = "" if source_ids is None else "WHERE source_id = ANY(:sids)"
        with engine.connect() as c:
            rows = c.execute(text(f"SELECT chunk_id, 1 - (embedding <=> CAST(:v AS vector)) FROM knowledge_vectors {where} "
                                  "ORDER BY embedding <=> CAST(:v AS vector) LIMIT :k"), {"v": _lit(vector), "k": k, "sids": source_ids})
            return [(int(i), float(sim)) for i, sim in rows]

    def count(self):
        with engine.connect() as c:
            return c.execute(text("SELECT count(*) FROM knowledge_vectors")).scalar()


def _lit(v) -> str:
    return "[" + ",".join(f"{x:.7g}" for x in v) + "]"


class ChromaStore:
    def __init__(self):
        import chromadb
        from chromadb.config import Settings as CS
        s = get_settings()
        self.client = chromadb.PersistentClient(path=str(s.chroma_dir), settings=CS(anonymized_telemetry=False))
        self.col = self.client.get_or_create_collection("knowledge", metadata={"hnsw:space": "cosine"})

    def upsert(self, ids, vectors, metas):
        self.col.upsert(ids=ids, embeddings=vectors, metadatas=metas)

    def delete_source(self, source_id: int):
        self.col.delete(where={"source_id": source_id})

    def query(self, vector, k: int, source_ids: list[int] | None = None):
        where = {"source_id": {"$in": source_ids}} if source_ids else None
        if source_ids is not None and not source_ids:
            return []
        n = self.col.count()
        if n == 0:
            return []
        r = self.col.query(query_embeddings=[vector], n_results=min(k, n), where=where)
        return [(int(i), 1 - d) for i, d in zip(r["ids"][0], r["distances"][0])]

    def count(self):
        return self.col.count()


class NumpyStore:
    """Vectors persisted as .npy + json index under data/vectors. Fine for tens of thousands of chunks."""
    def __init__(self):
        self.dir = get_settings().data_dir / "vectors"
        self.dir.mkdir(exist_ok=True)
        self._load()

    def _load(self):
        idx = self.dir / "index.json"
        if idx.exists():
            self.meta = json.loads(idx.read_text())
            self.mat = np.load(self.dir / "vectors.npy")
        else:
            self.meta, self.mat = [], np.zeros((0, 0), dtype=np.float32)

    def _save(self):
        np.save(self.dir / "vectors.npy", self.mat)
        (self.dir / "index.json").write_text(json.dumps(self.meta))

    def upsert(self, ids, vectors, metas):
        v = np.asarray(vectors, dtype=np.float32)
        v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
        keep = [i for i, m in enumerate(self.meta) if m["id"] not in set(ids)]
        self.meta = [self.meta[i] for i in keep] + [{"id": i, **m} for i, m in zip(ids, metas)]
        self.mat = np.vstack([self.mat[keep], v]) if self.mat.size else v
        self._save()

    def delete_source(self, source_id):
        keep = [i for i, m in enumerate(self.meta) if m["source_id"] != source_id]
        self.meta = [self.meta[i] for i in keep]
        self.mat = self.mat[keep] if self.mat.size else self.mat
        self._save()

    def query(self, vector, k, source_ids=None):
        if not self.meta:
            return []
        q = np.asarray(vector, dtype=np.float32)
        q /= np.linalg.norm(q) + 1e-9
        sims = self.mat @ q
        order = np.argsort(-sims)
        out = []
        for i in order:
            if source_ids is not None and self.meta[i]["source_id"] not in source_ids:
                continue
            out.append((int(self.meta[i]["id"]), float(sims[i])))
            if len(out) >= k:
                break
        return out

    def count(self):
        return len(self.meta)


def get_store():
    global _store
    with _lock:
        if _store is None:
            s = get_settings()
            want = s.vector_backend if s.vector_backend != "auto" else ("pgvector" if s.is_postgres else "chroma")
            cls = {"pgvector": PgVectorStore, "chroma": ChromaStore}.get(want, NumpyStore)
            try:
                _store = cls()
            except Exception as e:  # noqa: BLE001  the app stays usable; the admin overview names the store in use
                log.warning("%s vector store unavailable (%s); using the numpy store instead.", want, type(e).__name__)
                _store = NumpyStore()
    return _store
